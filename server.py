# server.py
# سيرفر API بسيط (Flask) بيقرأ نفس ملف players_data.json اللي البوت شغال بيه
# ويديه لصفحة الـ Mini App كـ JSON. شغّله على نفس السيرفر اللي البوت شغال عليه.

from flask import Flask, jsonify, request
from flask_cors import CORS
import json
import os
from datetime import datetime

app = Flask(__name__)
CORS(app)  # يسمح لصفحة الويب (على دومين مختلف) إنها تكلم السيرفر ده
@app.route('/')
def home():
    return "اليرفر يعمل بي نجاح"
PLAYERS_FILE = "players_data.json"

# ---- نفس البيانات الموجودة في بوت.py عشان الأرقام تتطابق ----
LEVELS = [
    {"name": "مبتدئ 🐣", "min_xp": 0},
    {"name": "متعلم 📚", "min_xp": 50},
    {"name": "منافس 🎯", "min_xp": 150},
    {"name": "محترف ⭐", "min_xp": 300},
    {"name": "خبير 🧠", "min_xp": 500},
    {"name": "أسطورة 🏆", "min_xp": 800},
    {"name": "ملك 👑", "min_xp": 1200}]

ACHIEVEMENTS = [
    {"id": "first_win", "name": "🏆 أول فوز", "reward": 10},
    {"id": "wins_10", "name": "🎖️ 10 انتصارات", "reward": 20},
    {"id": "wins_50", "name": "🏅 50 انتصار", "reward": 60},
    {"id": "streak_5", "name": "🔥 سلسلة 5 فوز متتالي", "reward": 25},
    {"id": "streak_10", "name": "⚡ سلسلة 10 فوز متتالي", "reward": 50},
    {"id": "games_100", "name": "🎮 100 مباراة", "reward": 30},
    {"id": "level_up", "name": "⭐ وصلت لمستوى محترف", "reward": 40},
    {"id": "legend", "name": "👑 وصلت لمستوى أسطورة", "reward": 100}]


def load_players():
    if os.path.exists(PLAYERS_FILE):
        with open(PLAYERS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}


def get_level(xp):
    level = LEVELS[0]
    for lvl in LEVELS:
        if xp >= lvl["min_xp"]:
            level = lvl
    next_level = None
    for lvl in LEVELS:
        if lvl["min_xp"] > xp:
            next_level = lvl
            break
    return level, next_level


def player_summary(uid, data):
    level, next_level = get_level(data.get("xp", 0))
    progress = 1.0
    if next_level:
        span = next_level["min_xp"] - level["min_xp"]
        got = data.get("xp", 0) - level["min_xp"]
        progress = round(got / span, 3) if span > 0 else 1.0
    return {
        "id": uid,
        "name": data.get("name", "لاعب"),
        "avatar": data.get("avatar", "👤"),
        "title": data.get("title", ""),
        "xp": data.get("xp", 0),
        "weekly_xp": data.get("weekly_xp", 0),
        "level": level["name"],
        "next_level": next_level["name"] if next_level else None,
        "level_progress": progress,
        "wins": data.get("wins", 0),
        "losses": data.get("losses", 0),
        "draws": data.get("draws", 0),
        "games_played": data.get("games_played", 0),
        "best_streak": data.get("best_streak", 0),
        "achievements": data.get("achievements", []),
        "referral_count": data.get("referral_count", 0),
    }


@app.route("/api/profile/<uid>")
def api_profile(uid):
    players = load_players()
    data = players.get(uid)
    if not data:
        return jsonify({"error": "player_not_found"}), 404
    return jsonify(player_summary(uid, data))


@app.route("/api/leaderboard")
def api_leaderboard():
    players = load_players()
    real = {k: v for k, v in players.items() if k != "_state"}
    ranked = sorted(real.items(), key=lambda x: x[1].get("xp", 0), reverse=True)[:20]
    return jsonify([player_summary(uid, d) for uid, d in ranked])


@app.route("/api/leaderboard/weekly")
def api_leaderboard_weekly():
    players = load_players()
    real = {k: v for k, v in players.items() if k != "_state"}
    ranked = sorted(real.items(), key=lambda x: x[1].get("weekly_xp", 0), reverse=True)[:20]
    return jsonify([player_summary(uid, d) for uid, d in ranked])


@app.route("/api/achievements/<uid>")
def api_achievements(uid):
    players = load_players()
    data = players.get(uid, {})
    have = set(data.get("achievements", []))
    result = [dict(a, unlocked=(a["id"] in have)) for a in ACHIEVEMENTS]
    return jsonify(result)


@app.route("/api/quests/<uid>")
def api_quests(uid):
    players = load_players()
    data = players.get(uid, {})
    dq = data.get("daily_quests", {"date": None, "quests": []})
    today = datetime.now().strftime("%Y-%m-%d")
    if dq.get("date") != today:
        return jsonify({"date": today, "quests": []})
    return jsonify(dq)


if __name__ == "__main__":
    # شغّله بالأمر: python3 server.py
    # لو عايزه يشتغل على بورت تاني: export PORT=8080 قبل التشغيل
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
