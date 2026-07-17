import telebot
from telebot import types
import random
import json
import os
import threading
from datetime import datetime

TOKEN = "8825317569:AAHySL61JToqx-0hs_-Iaz2uRfo8CcZz-2s"
bot = telebot.TeleBot(TOKEN)
game_rooms = {}

# رابط صفحة الـ Mini App بعد ما ترفعها على استضافة فيها HTTPS (زي GitHub Pages)
# عدّله لرابطك الحقيقي، وطول ما هو فاضي أو فيه YOUR_SERVER_DOMAIN مش هيظهر زرار التطبيق
MINIAPP_URL = "https://mohamed0003220.github.io/My-mini-app-bot/"

PLAYERS_FILE = "players_data.json"

def load_players():
    if os.path.exists(PLAYERS_FILE):
        with open(PLAYERS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}

def save_players(data):
    with open(PLAYERS_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

players_data = load_players()

def fix_player_data():
    for uid, data in players_data.items():
        if uid == "_state":
            continue
        for key in ["best_streak", "win_streak", "daily_bonus"]:
            if key not in data:
                data[key] = 0 if key != "daily_bonus" else None
        if "achievements" not in data: data["achievements"] = []
        if "title" not in data: data["title"] = ""
        if "avatar" not in data: data["avatar"] = "👤"
        if "friends" not in data: data["friends"] = []
        if "referred_by" not in data: data["referred_by"] = None
        if "referral_count" not in data: data["referral_count"] = 0
        if "weekly_xp" not in data: data["weekly_xp"] = 0
        if "daily_quests" not in data: data["daily_quests"] = {"date": None, "quests": [], "claimed": False}
        if "last_active" not in data: data["last_active"] = None
    if "_state" not in players_data:
        players_data["_state"] = {"week": None, "bot_username": None}
    save_players(players_data)

fix_player_data()
print("✅ تم تصحيح بيانات اللاعبين")

def new_player(name):
    return {"name": name, "xp": 0, "wins": 0, "losses": 0, "draws": 0, "games_played": 0,
            "win_streak": 0, "best_streak": 0, "daily_bonus": None, "achievements": [],
            "title": "", "avatar": "👤", "friends": [], "referred_by": None, "referral_count": 0,
            "weekly_xp": 0, "daily_quests": {"date": None, "quests": [], "claimed": False},
            "last_active": None}

def ensure_player(uid, name):
    if uid not in players_data:
        players_data[uid] = new_player(name)
        save_players(players_data)
    return players_data[uid]

def touch_active(uid):
    if uid in players_data:
        players_data[uid]["last_active"] = datetime.now().strftime("%Y-%m-%d %H:%M")

def display_name(data):
    prefix = (data.get("avatar", "👤") + " ")
    title = (" « " + data["title"] + " »") if data.get("title") else ""
    return prefix + data.get("name", "لاعب") + title

# ---------------- مكافحة السبام (الضغط المتكرر بسرعة) ----------------
_last_action_time = {}
def is_flooding(uid, min_interval=0.8):
    now = datetime.now().timestamp()
    last = _last_action_time.get(uid, 0)
    _last_action_time[uid] = now
    return (now - last) < min_interval

def generate_quiz_questions():
    questions = []
    capitals = {"مصر": "القاهرة", "السعودية": "الرياض", "فرنسا": "باريس", "إنجلترا": "لندن",
        "ألمانيا": "برلين", "إيطاليا": "روما", "إسبانيا": "مدريد", "روسيا": "موسكو",
        "الصين": "بكين", "اليابان": "طوكيو", "تركيا": "أنقرة", "السودان": "الخرطوم",
        "تونس": "تونس", "المغرب": "الرباط", "الأردن": "عمان", "سوريا": "دمشق",
        "العراق": "بغداد", "الإمارات": "أبوظبي", "قطر": "الدوحة", "الكويت": "الكويت",
        "لبنان": "بيروت", "فلسطين": "القدس", "اليمن": "صنعاء", "ليبيا": "طرابلس",
        "الجزائر": "الجزائر", "موريتانيا": "نواكشوط", "الصومال": "مقديشو", "جيبوتي": "جيبوتي",
        "أمريكا": "واشنطن", "كندا": "أوتاوا", "المكسيك": "مكسيكو", "البرازيل": "برازيليا",
        "الأرجنتين": "بوينس آيرس", "تشيلي": "سانتياغو", "بيرو": "ليما", "فنزويلا": "كاراكاس",
        "كولومبيا": "بوغوتا", "أستراليا": "كانبرا", "نيوزيلندا": "ويلينغتون",
        "الهند": "نيودلهي", "باكستان": "إسلام آباد", "إيران": "طهران", "أفغانستان": "كابول"}
    for country, capital in capitals.items():
        questions.append({"q": "ما هي عاصمة " + country + "؟", "a": capital})

    numbers = {"أيام الأسبوع": "7", "فصول السنة": "4", "ألوان قوس قزح": "7",
        "أرجل العنكبوت": "8", "أسنان الإنسان البالغ": "32", "كواكب المجموعة الشمسية": "8",
        "أحرف اللغة العربية": "28", "أيام الشهر": "30", "أشهر السنة": "12",
        "أركان الإسلام": "5", "أركان الإيمان": "6", "سور القرآن": "114",
        "أجزاء القرآن": "30", "صلوات الفرض": "5", "أنبياء ذكرهم القرآن": "25"}
    for thing, number in numbers.items():
        questions.append({"q": "كم عدد " + thing + "؟", "a": number})

    colors = {"السماء في النهار": "أزرق", "العشب": "أخضر", "الثلج": "أبيض",
        "الليل": "أسود", "البرتقال": "برتقالي", "البنفسج": "بنفسجي",
        "الورد الأحمر": "أحمر", "الذهب": "أصفر", "الفضة": "رمادي"}
    for item, color in colors.items():
        questions.append({"q": "ما هو لون " + item + "؟", "a": color})

    islamic = [
        {"q": "من هو أول الخلفاء الراشدين؟", "a": "أبو بكر"},
        {"q": "من هو ثاني الخلفاء الراشدين؟", "a": "عمر"},
        {"q": "من هو ثالث الخلفاء الراشدين؟", "a": "عثمان"},
        {"q": "من هو رابع الخلفاء الراشدين؟", "a": "علي"},
        {"q": "من هو خاتم الأنبياء؟", "a": "محمد"},
        {"q": "ما هي أول سورة في القرآن؟", "a": "الفاتحة"},
        {"q": "ما هي آخر سورة في القرآن؟", "a": "الناس"},
        {"q": "من هو أبو الأنبياء؟", "a": "إبراهيم"},
        {"q": "ما هي القبلة التي نصلي إليها؟", "a": "الكعبة"},
        {"q": "أين تقع الكعبة؟", "a": "مكة"},
        {"q": "ما هو شهر الصيام؟", "a": "رمضان"},
        {"q": "ما هي ليلة القدر؟", "a": "27 رمضان"},
        {"q": "من هو مؤسس الدولة الأموية؟", "a": "معاوية"},
        {"q": "من هو مؤسس الدولة العباسية؟", "a": "أبو العباس"},
        {"q": "من هو مؤسس الدولة العثمانية؟", "a": "عثمان الأول"}]
    questions.extend(islamic)

    scientific = [
        {"q": "ما هو أكبر كوكب في المجموعة الشمسية؟", "a": "المشتري"},
        {"q": "ما هو أقرب كوكب إلى الشمس؟", "a": "عطارد"},
        {"q": "ما هو أسرع حيوان في العالم؟", "a": "الفهد"},
        {"q": "ما هو أثقل حيوان في العالم؟", "a": "الحوت الأزرق"},
        {"q": "ما هو أكبر عضو في جسم الإنسان؟", "a": "الجلد"},
        {"q": "كم عدد عظام جسم الإنسان؟", "a": "206"},
        {"q": "ما هو أقرب نجم إلى الأرض؟", "a": "الشمس"},
        {"q": "ما هو أطول نهر في العالم؟", "a": "النيل"},
        {"q": "ما هي أعلى قمة في العالم؟", "a": "إيفرست"},
        {"q": "ما هو أخفض مكان في العالم؟", "a": "البحر الميت"},
        {"q": "ما هو العنصر الأكثر وفرة في الأرض؟", "a": "الأكسجين"},
        {"q": "ما هو العنصر الأكثر وفرة في الكون؟", "a": "الهيدروجين"},
        {"q": "كم درجة حرارة غليان الماء؟", "a": "100"},
        {"q": "كم درجة حرارة تجمد الماء؟", "a": "0"},
        {"q": "ما هي سرعة الضوء؟", "a": "300000 كم/ث"},
        {"q": "من هو مكتشف الجاذبية؟", "a": "نيوتن"},
        {"q": "من هو مكتشف النسبية؟", "a": "أينشتاين"},
        {"q": "من هو مؤسس علم الجبر؟", "a": "الخوارزمي"},
        {"q": "من هو مؤسس علم الطب الحديث؟", "a": "ابن سينا"},
        {"q": "من هو مكتشف الدورة الدموية؟", "a": "ابن النفيس"}]
    questions.extend(scientific)

    historical_geo = [
        {"q": "ما هي أكبر دولة في العالم مساحة؟", "a": "روسيا"},
        {"q": "ما هي أصغر دولة في العالم؟", "a": "الفاتيكان"},
        {"q": "ما هي أكبر دولة عربية مساحة؟", "a": "السعودية"},
        {"q": "ما هي أكبر بحيرة في العالم؟", "a": "بحر قزوين"},
        {"q": "ما هي أعمق بحيرة في العالم؟", "a": "بايكال"},
        {"q": "ما هي أكبر صحراء في العالم؟", "a": "الصحراء الكبرى"},
        {"q": "ما هي أكبر جزيرة في العالم؟", "a": "جرينلاند"},
        {"q": "ما هو أكبر محيط في العالم؟", "a": "المحيط الهادئ"},
        {"q": "كم عدد قارات العالم؟", "a": "7"},
        {"q": "ما هي أكبر قارة في العالم؟", "a": "آسيا"},
        {"q": "من هو مكتشف أمريكا؟", "a": "كولومبوس"},
        {"q": "من هو قائد معركة القادسية؟", "a": "سعد بن أبي وقاص"},
        {"q": "من هو قائد معركة اليرموك؟", "a": "خالد بن الوليد"},
        {"q": "من هو قائد معركة حطين؟", "a": "صلاح الدين"},
        {"q": "من هو مؤسس مصر الحديثة؟", "a": "محمد علي"}]
    questions.extend(historical_geo)

    math = [
        {"q": "5 + 7 = ?", "a": "12"}, {"q": "12 × 3 = ?", "a": "36"},
        {"q": "45 ÷ 9 = ?", "a": "5"}, {"q": "8 × 8 = ?", "a": "64"},
        {"q": "15 + 25 = ?", "a": "40"}, {"q": "7 × 8 = ?", "a": "56"},
        {"q": "100 - 35 = ?", "a": "65"}, {"q": "9 × 6 = ?", "a": "54"},
        {"q": "24 ÷ 4 = ?", "a": "6"}, {"q": "50 - 10 = ?", "a": "40"},
        {"q": "3 × 3 × 3 = ?", "a": "27"}, {"q": "81 ÷ 9 = ?", "a": "9"},
        {"q": "16 + 24 = ?", "a": "40"}, {"q": "7 × 6 = ?", "a": "42"},
        {"q": "90 - 45 = ?", "a": "45"}, {"q": "4 × 4 = ?", "a": "16"},
        {"q": "72 ÷ 8 = ?", "a": "9"}, {"q": "25 + 15 = ?", "a": "40"},
        {"q": "6 × 7 = ?", "a": "42"}, {"q": "64 ÷ 8 = ?", "a": "8"},
        {"q": "12 + 12 = ?", "a": "24"}, {"q": "20 - 7 = ?", "a": "13"},
        {"q": "6 × 6 = ?", "a": "36"}, {"q": "49 ÷ 7 = ?", "a": "7"},
        {"q": "11 × 11 = ?", "a": "121"}]
    questions.extend(math)

    cultural = [
        {"q": "من هو شاعر النيل؟", "a": "حافظ إبراهيم"},
        {"q": "من هو أمير الشعراء؟", "a": "أحمد شوقي"},
        {"q": "من هو صاحب كتاب الأغاني؟", "a": "أبو الفرج الأصفهاني"},
        {"q": "من هو صاحب كتاب العقد الفريد؟", "a": "ابن عبد ربه"},
        {"q": "من هو صاحب كتاب البخلاء؟", "a": "الجاحظ"},
        {"q": "من هو صاحب كتاب الأم؟", "a": "الشافعي"},
        {"q": "من هو صاحب كتاب الرسالة؟", "a": "الشافعي"},
        {"q": "من هو صاحب كتاب الموطأ؟", "a": "مالك"},
        {"q": "من هو صاحب صحيح البخاري؟", "a": "البخاري"},
        {"q": "من هو صاحب صحيح مسلم؟", "a": "مسلم"},
        {"q": "من هو صاحب كتاب السنن؟", "a": "أبو داود"},
        {"q": "من هو صاحب كتاب الجامع؟", "a": "الترمذي"},
        {"q": "من هو صاحب كتاب المسند؟", "a": "أحمد بن حنبل"},
        {"q": "من هو صاحب تفسير القرآن؟", "a": "ابن كثير"},
        {"q": "من هو صاحب السيرة النبوية؟", "a": "ابن هشام"}]
    questions.extend(cultural)

    while len(questions) < 10000:
        questions.append(random.choice(questions))
    return questions

def generate_tf_questions():
    questions = []
    true_facts = [
        "الأرض تدور حول الشمس", "الماء يغلي على درجة 100 مئوية",
        "النملة أقوى من وزنها", "الحوت من الثدييات",
        "الذهب عنصر كيميائي", "الصقر أسرع من الفهد",
        "المحيط الهادئ أكبر محيط", "الدولفين من الثدييات",
        "النحلة تنتج العسل", "البرق أسرع من الصوت",
        "الأرض كروية", "الشمس نجم",
        "القمر يدور حول الأرض", "الإنسان يتنفس بالأكسجين",
        "النباتات تنتج الأكسجين", "الماء يتجمد على درجة 0",
        "الحديد يصدأ", "الكهرباء تنتج من المولدات",
        "الضوء أسرع من الصوت", "الأرض لها جاذبية",
        "النار ساخنة", "الثلج بارد",
        "السماء زرقاء", "العشب أخضر",
        "الذهب أصفر", "الماء سائل",
        "الهواء غاز", "الحجر صلب",
        "القطط لديها 4 أرجل", "الكلاب لديها 4 أرجل",
        "الطيور لها جناحان", "الأسماك تعيش في الماء",
        "النباتات تحتاج ضوء", "الإنسان يحتاج أكسجين",
        "الأرض عمرها مليارات السنين", "الكون واسع جداً",
        "النجوم بعيدة جداً", "المجرة تحتوي على نجوم",
        "الصلاة فريضة على المسلمين", "الزكاة ركن من أركان الإسلام",
        "الصيام ركن من أركان الإسلام", "الحج ركن من أركان الإسلام",
        "الشهادة ركن من أركان الإسلام", "القرآن كلام الله",
        "محمد رسول الله", "النيل أطول نهر في العالم",
        "إيفرست أعلى قمة في العالم", "روسيا أكبر دولة في العالم",
        "الفاتيكان أصغر دولة في العالم"]

    false_facts = [
        "القمر يضيء بنفسه", "الأرض مسطحة",
        "الحوت من الأسماك", "الشمس أصغر من الأرض",
        "البطريق يستطيع الطيران", "الإنسان يتنفس من الجلد",
        "الأفعى من الثدييات", "القرد يأكل اللحم فقط",
        "الثلج أسود اللون", "الأفعى لها أرجل",
        "القارة القطبية الجنوبية أكبر قارة", "التمساح يبكي",
        "الذهب أبيض اللون", "الفضة صفراء اللون",
        "الماء يحترق", "النار باردة",
        "الثلج ساخن", "السماء خضراء",
        "العشب أزرق", "الماء غاز",
        "الهواء سائل", "الحجر ناعم",
        "القطط لديها 5 أرجل", "الكلاب لديها 3 أرجل",
        "الطيور لها 4 أجنحة", "الأسماك تعيش على اليابسة",
        "النباتات لا تحتاج ضوء", "الإنسان لا يحتاج أكسجين",
        "الأرض عمرها أيام فقط", "الكون صغير جداً",
        "النجوم قريبة جداً", "المجرة لا تحتوي على نجوم",
        "البرق أبطأ من الصوت", "المحيط الأطلسي أكبر محيط",
        "الفهد أبطأ من السلحفاة", "الذهب غير موصل للكهرباء",
        "الماء لا يغلي", "النملة لا تستطيع رفع وزنها",
        "الحج ليس ركن من أركان الإسلام", "الزكاة ليست ركن من أركان الإسلام",
        "الصيام ليس ركن من أركان الإسلام", "الصلاة ليست فريضة",
        "القرآن ليس كلام الله", "محمد ليس رسول الله",
        "النيل أقصر نهر في العالم", "إيفرست أخفض قمة في العالم",
        "الفاتيكان أكبر دولة في العالم"]

    for i in range(5000):
        questions.append({"q": random.choice(true_facts), "a": True})
        questions.append({"q": random.choice(false_facts), "a": False})
    random.shuffle(questions)
    return questions

print("⏳ جاري توليد الأسئلة...")
quiz_questions = generate_quiz_questions()
true_false_questions = generate_tf_questions()
print("✅ تم توليد " + str(len(quiz_questions)) + " سؤال للأسئلة العامة")
print("✅ تم توليد " + str(len(true_false_questions)) + " سؤال لصح أو خطأ")

LEVELS = [
    {"name": "مبتدئ 🐣", "min_xp": 0},
    {"name": "متعلم 📚", "min_xp": 50},
    {"name": "منافس 🎯", "min_xp": 150},
    {"name": "محترف ⭐", "min_xp": 300},
    {"name": "خبير 🧠", "min_xp": 500},
    {"name": "أسطورة 🏆", "min_xp": 800},
    {"name": "ملك 👑", "min_xp": 1200}]

MAX_SCORE = 10

def get_level(xp):
    level = LEVELS[0]
    for lvl in LEVELS:
        if xp >= lvl["min_xp"]:
            level = lvl
    return level

def check_tournament_winner(room):
    p1, p2 = room["players"]
    if room["scores"].get(p1, 0) >= MAX_SCORE:
        return p1
    if room["scores"].get(p2, 0) >= MAX_SCORE:
        return p2
    return None

TOURNAMENT_WIN_XP = 10

# ---------------- الإنجازات ----------------
ACHIEVEMENTS = [
    {"id": "first_win", "name": "🏆 أول فوز", "reward": 10, "cond": lambda d: d["wins"] >= 1},
    {"id": "wins_10", "name": "🎖️ 10 انتصارات", "reward": 20, "cond": lambda d: d["wins"] >= 10},
    {"id": "wins_50", "name": "🏅 50 انتصار", "reward": 60, "cond": lambda d: d["wins"] >= 50},
    {"id": "streak_5", "name": "🔥 سلسلة 5 فوز متتالي", "reward": 25, "cond": lambda d: d["best_streak"] >= 5},
    {"id": "streak_10", "name": "⚡ سلسلة 10 فوز متتالي", "reward": 50, "cond": lambda d: d["best_streak"] >= 10},
    {"id": "games_100", "name": "🎮 100 مباراة", "reward": 30, "cond": lambda d: d["games_played"] >= 100},
    {"id": "level_up", "name": "⭐ وصلت لمستوى محترف", "reward": 40, "cond": lambda d: d["xp"] >= 300},
    {"id": "legend", "name": "👑 وصلت لمستوى أسطورة", "reward": 100, "cond": lambda d: d["xp"] >= 800},
]

def check_achievements(uid):
    data = players_data.get(uid)
    if not data: return []
    unlocked = []
    have = data.get("achievements", [])
    for ach in ACHIEVEMENTS:
        if ach["id"] not in have and ach["cond"](data):
            have.append(ach["id"])
            data["xp"] = data.get("xp", 0) + ach["reward"]
            unlocked.append(ach)
    data["achievements"] = have
    return unlocked

# ---------------- الألقاب والصور الرمزية ----------------
TITLES = [
    {"name": "المحارب ⚔️", "cost": 50}, {"name": "العبقري 🧠", "cost": 100},
    {"name": "الأسطورة 🌟", "cost": 200}, {"name": "الملك 👑", "cost": 400},
    {"name": "الرهيب 💀", "cost": 600}, {"name": "الأفعى 🐍", "cost": 800}]

AVATARS = ["👤", "🦁", "🐉", "🦅", "🐺", "🦊", "🐯", "🦈", "🥷", "🤖", "👽", "🧙", "🥋", "🎯"]

# ---------------- المهام اليومية ----------------
QUEST_TEMPLATES = [
    {"id": "play3", "text": "العب 3 مباريات", "goal": 3, "track": "games_played", "reward": 15},
    {"id": "win2", "text": "اربح مباراتين", "goal": 2, "track": "wins", "reward": 20},
    {"id": "win1", "text": "اربح مباراة واحدة", "goal": 1, "track": "wins", "reward": 10},
    {"id": "play5", "text": "العب 5 مباريات", "goal": 5, "track": "games_played", "reward": 25}]

def get_today_quests(uid):
    today = datetime.now().strftime("%Y-%m-%d")
    data = players_data[uid]
    dq = data.get("daily_quests", {"date": None, "quests": [], "claimed": False})
    if dq.get("date") != today:
        random.seed(uid + today)
        chosen = random.sample(QUEST_TEMPLATES, 2)
        random.seed()
        dq = {"date": today, "quests": [dict(q, progress=0, done=False, claimed=False) for q in chosen]}
        data["daily_quests"] = dq
        save_players(players_data)
    return dq

def update_quests_progress(uid, games_played_delta=0, wins_delta=0):
    if uid not in players_data: return []
    dq = get_today_quests(uid)
    completed_now = []
    for q in dq["quests"]:
        if q["done"]: continue
        if q["track"] == "games_played": q["progress"] += games_played_delta
        elif q["track"] == "wins": q["progress"] += wins_delta
        if q["progress"] >= q["goal"]:
            q["done"] = True
            q["progress"] = q["goal"]
            players_data[uid]["xp"] = players_data[uid].get("xp", 0) + q["reward"]
            completed_now.append(q)
    return completed_now

def record_tournament_result(room, winner_id):
    p1, p2 = room["players"]
    loser_id = p2 if winner_id == p1 else p1
    winner_name = room["names"].get(winner_id, "لاعب")
    loser_name = room["names"].get(loser_id, "لاعب")
    wuid, luid = str(winner_id), str(loser_id)
    if wuid not in players_data:
        players_data[wuid] = new_player(winner_name)
    if luid not in players_data:
        players_data[luid] = new_player(loser_name)
    players_data[wuid]["xp"] = players_data[wuid].get("xp", 0) + TOURNAMENT_WIN_XP
    players_data[wuid]["weekly_xp"] = players_data[wuid].get("weekly_xp", 0) + TOURNAMENT_WIN_XP
    players_data[wuid]["wins"] = players_data[wuid].get("wins", 0) + 1
    players_data[wuid]["games_played"] = players_data[wuid].get("games_played", 0) + 1
    players_data[wuid]["win_streak"] = players_data[wuid].get("win_streak", 0) + 1
    if players_data[wuid]["win_streak"] > players_data[wuid].get("best_streak", 0):
        players_data[wuid]["best_streak"] = players_data[wuid]["win_streak"]
    players_data[luid]["losses"] = players_data[luid].get("losses", 0) + 1
    players_data[luid]["games_played"] = players_data[luid].get("games_played", 0) + 1
    players_data[luid]["win_streak"] = 0
    quests_done_w = update_quests_progress(wuid, games_played_delta=1, wins_delta=1)
    quests_done_l = update_quests_progress(luid, games_played_delta=1, wins_delta=0)
    unlocked = check_achievements(wuid)
    save_players(players_data)
    extra = ""
    for ach in unlocked:
        extra += "\n🎉 إنجاز جديد: <b>" + ach["name"] + "</b> (+" + str(ach["reward"]) + " XP)"
    for q in quests_done_w:
        extra += "\n📋 أكملت مهمة: <b>" + q["text"] + "</b> (+" + str(q["reward"]) + " XP)"
    return extra

def build_winner_box(room, tournament_winner, extra_notice=""):
    winner_name = room['names'].get(tournament_winner, 'الفائز')
    box = ("\n\n" + ("🎊" * 10) +
            "\n🏆 <b>مبروك</b> 🏆\n👑 " + winner_name + " 👑\n" +
            ("🎊" * 10))
    if extra_notice:
        box += extra_notice
    return box

def get_xo_keyboard(board, room_code, win_line=None):
    markup = types.InlineKeyboardMarkup(row_width=3)
    buttons = []
    win_line = win_line or []
    for i in range(9):
        if i in win_line:
            text = "✅" if board[i] == "X" else "🟢"
        elif board[i] == "X": text = "🔴"
        elif board[i] == "O": text = "🔵"
        else: text = "⬜"
        buttons.append(types.InlineKeyboardButton(text, callback_data="xo_" + room_code + "_" + str(i)))
    markup.add(*buttons)
    return markup

def get_tf_markup(code):
    markup = types.InlineKeyboardMarkup(row_width=2)
    markup.add(
        types.InlineKeyboardButton("✅ صح", callback_data="tf_" + code + "_true"),
        types.InlineKeyboardButton("❌ خطأ", callback_data="tf_" + code + "_false"))
    return markup

def check_winner(board):
    wins = [(0,1,2), (3,4,5), (6,7,8), (0,3,6), (1,4,7), (2,5,8), (0,4,8), (2,4,6)]
    for a, b, c in wins:
        if board[a] == board[b] == board[c] and board[a] != " ":
            return board[a]
    if " " not in board: return "tie"
    return None

def get_win_line(board):
    wins = [(0,1,2), (3,4,5), (6,7,8), (0,3,6), (1,4,7), (2,5,8), (0,4,8), (2,4,6)]
    for a, b, c in wins:
        if board[a] == board[b] == board[c] and board[a] != " ":
            return [a, b, c]
    return None

WELCOME_MESSAGES = [
    "🎮 أهلاً بك في عالم المتعة والتحديات!",
    "🌟 مرحباً! استعد للتحدي والمغامرة!",
    "🏆 أهلاً بك! لنبدأ اللعب ونكسب النقاط!",
    "🎯 مرحباً! اختر لعبتك المفضلة وابدأ!",
    "🔥 أهلاً بك! المغامرة تبدأ الآن!",
    "💪 مرحباً! حان وقت التحدي والإثارة!",
    "🎪 أهلاً بك! عالم من الألعاب في انتظارك!",
    "⭐ مرحباً! كن بطلنا القادم!"]

ADMIN_IDS = [8013629491]

@bot.message_handler(commands=['start'])
def start(message):
    user_id = str(message.chat.id)
    user_name = message.from_user.first_name or "صديقي"
    parts = (message.text or "").split()
    ref_payload = parts[1] if len(parts) > 1 else None
    is_new = user_id not in players_data
    if is_new:
        players_data[user_id] = new_player(message.from_user.first_name)
        if ref_payload and ref_payload.isdigit() and ref_payload != user_id and ref_payload in players_data:
            players_data[user_id]["referred_by"] = ref_payload
            players_data[user_id]["xp"] += 10
            players_data[ref_payload]["xp"] = players_data[ref_payload].get("xp", 0) + 20
            players_data[ref_payload]["referral_count"] = players_data[ref_payload].get("referral_count", 0) + 1
            try:
                bot.send_message(int(ref_payload), "🎉 صديق دخل بدعوتك وكسبت <b>20 XP</b>! شكراً لنشرك للبوت 🙌", parse_mode="HTML")
            except: pass
        save_players(players_data)
        welcome = random.choice(WELCOME_MESSAGES)
        sep = "─" * 30
        text = ("🎉 <b>أهلاً بك يا " + user_name + "!</b> 🎉\n\n" + welcome + "\n\n"
                "🎮 <b>هذا بوت الألعاب الشامل!</b>\n" + sep + "\n"
                "✅ اختر اللعبة التي تريدها\n✅ تحدى أصدقائك\n"
                "✅ اكسب النقاط والمستويات\n✅ كن في قائمة المتصدرين\n\n"
                "💡 <b>نصيحة:</b> العب يومياً للحصول على مكافآت إضافية!\n"
                + sep + "\n🎯 اختر ما تريد من الأزرار 👇")
        if ref_payload and players_data[user_id]["referred_by"]:
            text += "\n\n🔗 حصلت على <b>10 XP</b> إضافية لدخولك برابط دعوة!"
    else:
        text = "🎮 <b>أهلاً بعودتك يا " + user_name + "!</b>\n\nاختر ما تريد من الأزرار 👇"
    touch_active(user_id)
    save_players(players_data)
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    if MINIAPP_URL and MINIAPP_URL.startswith("https://") and "YOUR_SERVER_DOMAIN" not in MINIAPP_URL:
        markup.add(types.KeyboardButton("🎮 افتح التطبيق", web_app=types.WebAppInfo(url=MINIAPP_URL)))
    markup.add('🏠 إنشاء غرفة', '🚪 دخول لي  لغرفة')
    markup.add('🤖 لعب ضد الروبوت', '🎲 لعب عشوائي')
    markup.add('⚙️ إعدادات الشات')
    markup.add('👤 ملفي', '🏆 المتصدرين')
    markup.add('📅 ترتيب الأسبوع', '📋 مهام اليوم')
    markup.add('🏅 إنجازاتي', '🎖️ الألقاب والصور')
    markup.add('👥 أصدقائي', '🔗 ادعُ صديق')
    markup.add('🎁 مكافأة يومية', '💡 نصيحة اليوم')
    markup.add('💰 تبرع', '🚀 Start')
    if message.chat.id in ADMIN_IDS:
        markup.add('🛠️ لوحة الأدمن', '🔍 كشف الغش')
    bot.send_message(message.chat.id, text, parse_mode="HTML", reply_markup=markup)



@bot.message_handler(func=lambda m: m.text == '🚀 Start')
def handle_start_btn(message): start(message)

@bot.message_handler(func=lambda m: m.text == '💰 تبرع')
def donate(message):
    text = ("💚 <b>ادعم استمرارية البوت!</b>\n\n"
            "بتبرعك البسيط بتساعدنا نفضل نطور البوت ونضيف ألعاب وميزات جديدة، وتفضل الخدمة مجانية للجميع.\n\n"
            "🙏 أي مبلغ، مهما كان بسيط، فرق كبير بالنسبالنا.\n\n"
            "📱 <b>فودافون كاش:</b>\n<code>01031056966</code>\n\n"
            "شكراً لدعمك ❤️")
    bot.send_message(message.chat.id, text, parse_mode="HTML")

@bot.message_handler(func=lambda m: m.text == '🎁 مكافأة يومية')
def daily_bonus(message):
    user_id = str(message.chat.id)
    today = datetime.now().strftime("%Y-%m-%d")
    ensure_player(user_id, message.from_user.first_name)
    if players_data[user_id].get("daily_bonus") == today:
        bot.send_message(message.chat.id, "⚠️ أخذت المكافأة اليومية بالفعل!")
        return
    bonus = random.randint(5, 15)
    players_data[user_id]["xp"] += bonus
    players_data[user_id]["daily_bonus"] = today
    save_players(players_data)
    bot.send_message(message.chat.id, "🎁 <b>مكافأة يومية!</b>\n\n⭐ +" + str(bonus) + " XP", parse_mode="HTML")

@bot.message_handler(func=lambda m: m.text == '💡 نصيحة اليوم')
def daily_tip(message):
    tips = ["💡 العب يومياً لمكافآت إضافية!", "💡 كل فوز يزيد نقاطك!",
            "💡 جرب جميع الألعاب!", "💡 10 انتصارات = لقب جديد!",
            "💡 العب بتركيز عشان تكسب أكثر!"]
    bot.send_message(message.chat.id, random.choice(tips))

@bot.message_handler(func=lambda m: m.text == '👤 ملفي')
def my_profile(message):
    user_id = str(message.chat.id)
    ensure_player(user_id, message.from_user.first_name)
    touch_active(user_id); save_players(players_data)
    data = players_data[user_id]
    level = get_level(data["xp"])
    text = ("👤 <b>" + display_name(data) + "</b>\n\n🏅 المستوى: <b>" + level['name'] + "</b>\n"
            "⭐ النقاط: <b>" + str(data['xp']) + "</b> XP\n\n📊 <b>الإحصائيات</b>\n"
            "🏆 الفوز: <b>" + str(data['wins']) + "</b>\n💔 الخسارة: <b>" + str(data['losses']) + "</b>\n"
            "🤝 التعادل: <b>" + str(data['draws']) + "</b>\n🎯 المباريات: <b>" + str(data['games_played']) + "</b>\n"
            "🔥 أطول سلسلة: <b>" + str(data['best_streak']) + "</b>\n"
            "🏅 الإنجازات: <b>" + str(len(data.get('achievements', []))) + "/" + str(len(ACHIEVEMENTS)) + "</b>\n"
            "👥 عدد اللي دعوتهم: <b>" + str(data.get('referral_count', 0)) + "</b>")
    bot.send_message(message.chat.id, text, parse_mode="HTML")

@bot.message_handler(func=lambda m: m.text == '🏆 المتصدرين')
def leaderboard(message):
    real_players = {k: v for k, v in players_data.items() if k != "_state"}
    if not real_players:
        bot.send_message(message.chat.id, "❌ لا يوجد لاعبين حتى الآن!")
        return
    sorted_players = sorted(real_players.items(), key=lambda x: x[1]["xp"], reverse=True)
    sep = "─" * 24
    text = "🏆 <b>لوحة المتصدرين</b>\n" + sep + "\n\n"
    for i, (uid, data) in enumerate(sorted_players[:10], 1):
        level = get_level(data["xp"])
        medal = "🥇" if i == 1 else "🥈" if i == 2 else "🥉" if i == 3 else "▫️ " + str(i)
        text += (medal + " <b>" + display_name(data) + "</b>\n"
                 "⭐ " + str(data['xp']) + " XP   |   🏅 " + level['name'] + "\n\n")
    text += sep
    bot.send_message(message.chat.id, text, parse_mode="HTML")

@bot.message_handler(func=lambda m: m.text == '📅 ترتيب الأسبوع')
def weekly_leaderboard(message):
    real_players = {k: v for k, v in players_data.items() if k != "_state"}
    if not real_players:
        bot.send_message(message.chat.id, "❌ لا يوجد لاعبين حتى الآن!")
        return
    sorted_players = sorted(real_players.items(), key=lambda x: x[1].get("weekly_xp", 0), reverse=True)
    sep = "─" * 24
    text = "📅 <b>ترتيب هذا الأسبوع</b>\n" + sep + "\n\n"
    any_points = False
    for i, (uid, data) in enumerate(sorted_players[:10], 1):
        if data.get("weekly_xp", 0) <= 0: continue
        any_points = True
        medal = "🥇" if i == 1 else "🥈" if i == 2 else "🥉" if i == 3 else "▫️ " + str(i)
        text += (medal + " <b>" + display_name(data) + "</b>\n"
                 "⭐ " + str(data.get('weekly_xp', 0)) + " XP هذا الأسبوع\n\n")
    if not any_points:
        text += "لسه محدش كسب نقاط الأسبوع ده، ابدأ العب! 🎮"
    text += sep
    text += "\n🎁 أعلى لاعب في نهاية الأسبوع ياخد مكافأة خاصة!"
    bot.send_message(message.chat.id, text, parse_mode="HTML")

@bot.message_handler(func=lambda m: m.text == '🏅 إنجازاتي')
def my_achievements(message):
    user_id = str(message.chat.id)
    ensure_player(user_id, message.from_user.first_name)
    data = players_data[user_id]
    have = set(data.get("achievements", []))
    sep = "─" * 24
    text = "🏅 <b>إنجازاتي (" + str(len(have)) + "/" + str(len(ACHIEVEMENTS)) + ")</b>\n" + sep + "\n\n"
    for ach in ACHIEVEMENTS:
        mark = "✅" if ach["id"] in have else "🔒"
        text += mark + " " + ach["name"] + " (+" + str(ach["reward"]) + " XP)\n"
    bot.send_message(message.chat.id, text, parse_mode="HTML")

@bot.message_handler(func=lambda m: m.text == '📋 مهام اليوم')
def daily_quests_view(message):
    user_id = str(message.chat.id)
    ensure_player(user_id, message.from_user.first_name)
    dq = get_today_quests(user_id)
    save_players(players_data)
    sep = "─" * 24
    text = "📋 <b>مهام اليوم</b>\n" + sep + "\n\n"
    for q in dq["quests"]:
        mark = "✅" if q["done"] else "⏳"
        text += mark + " " + q["text"] + " (" + str(min(q["progress"], q["goal"])) + "/" + str(q["goal"]) + ") — +" + str(q["reward"]) + " XP\n"
    text += "\n" + sep + "\nالمهام بتتجدد كل يوم، وبتتحدث تلقائياً وأنت بتلعب."
    bot.send_message(message.chat.id, text, parse_mode="HTML")

@bot.message_handler(func=lambda m: m.text == '🎖️ الألقاب والصور')
def titles_avatars_menu(message):
    user_id = str(message.chat.id)
    ensure_player(user_id, message.from_user.first_name)
    data = players_data[user_id]
    markup2 = types.InlineKeyboardMarkup(row_width=2)
    buttons = []
    for i, t in enumerate(TITLES):
        buttons.append(types.InlineKeyboardButton("🎖️ " + t["name"] + " (" + str(t["cost"]) + " XP)", callback_data="buytitle_" + str(i)))
    markup2.add(*buttons)
    av_buttons = [types.InlineKeyboardButton(a, callback_data="setavatar_" + a) for a in AVATARS]
    markup2.add(*av_buttons)
    text = ("🎖️ <b>الألقاب</b> (اشتري بنقاطك، رصيدك: " + str(data.get("xp", 0)) + " XP)\n\n"
            "🖼️ <b>الصور الرمزية</b> (مجانية)\n\nاختر من تحت:")
    bot.send_message(message.chat.id, text, parse_mode="HTML", reply_markup=markup2)

@bot.callback_query_handler(func=lambda call: call.data.startswith("buytitle_"))
def buy_title(call):
    uid = str(call.message.chat.id)
    ensure_player(uid, call.from_user.first_name)
    idx = int(call.data.split("_")[1])
    t = TITLES[idx]
    data = players_data[uid]
    if data.get("xp", 0) < t["cost"]:
        bot.answer_callback_query(call.id, "❌ رصيدك مش كفاية (محتاج " + str(t["cost"]) + " XP)")
        return
    data["xp"] -= t["cost"]
    data["title"] = t["name"]
    save_players(players_data)
    bot.answer_callback_query(call.id, "✅ اتفعل لقب: " + t["name"])
    bot.send_message(call.message.chat.id, "🎖️ لقبك دلوقتي: <b>" + t["name"] + "</b>", parse_mode="HTML")

@bot.callback_query_handler(func=lambda call: call.data.startswith("setavatar_"))
def set_avatar(call):
    uid = str(call.message.chat.id)
    ensure_player(uid, call.from_user.first_name)
    avatar = call.data.split("_", 1)[1]
    players_data[uid]["avatar"] = avatar
    save_players(players_data)
    bot.answer_callback_query(call.id, "✅ اتغيرت صورتك لـ " + avatar)

@bot.message_handler(func=lambda m: m.text == '👥 أصدقائي')
def friends_list(message):
    user_id = str(message.chat.id)
    ensure_player(user_id, message.from_user.first_name)
    friends = players_data[user_id].get("friends", [])
    sep = "─" * 24
    text = "👥 <b>أصدقائي (" + str(len(friends)) + ")</b>\n" + sep + "\n\n"
    if not friends:
        text += "لسه معندكش أصدقاء مضافين.\n\n"
    else:
        for fid in friends:
            fdata = players_data.get(fid)
            if not fdata: continue
            level = get_level(fdata["xp"])
            text += "• " + display_name(fdata) + " — ⭐ " + str(fdata["xp"]) + " XP | 🏅 " + level["name"] + "\n"
    text += "\nعشان تضيف صديق، ابعت الأمر:\n<code>/اضف_صديق ID</code>\nممكن تاخد الـID بتاعك من زر '🔗 ادعُ صديق'."
    bot.send_message(message.chat.id, text, parse_mode="HTML")

@bot.message_handler(commands=['اضف_صديق'])
def add_friend(message):
    user_id = str(message.chat.id)
    ensure_player(user_id, message.from_user.first_name)
    parts = message.text.split()
    if len(parts) < 2 or not parts[1].isdigit():
        bot.send_message(message.chat.id, "❌ اكتب الأمر كده: /اضف_صديق 123456789")
        return
    friend_id = parts[1]
    if friend_id == user_id:
        bot.send_message(message.chat.id, "❌ متقدرش تضيف نفسك!")
        return
    if friend_id not in players_data:
        bot.send_message(message.chat.id, "❌ مفيش لاعب بهذا الـID، لازم يكون بدأ البوت قبل كده.")
        return
    players_data[user_id].setdefault("friends", [])
    players_data[friend_id].setdefault("friends", [])
    if friend_id not in players_data[user_id]["friends"]:
        players_data[user_id]["friends"].append(friend_id)
    if user_id not in players_data[friend_id]["friends"]:
        players_data[friend_id]["friends"].append(user_id)
    save_players(players_data)
    bot.send_message(message.chat.id, "✅ اتضاف صديقك بنجاح!")
    try:
        bot.send_message(int(friend_id), "👥 " + (message.from_user.first_name or "حد") + " ضافك كصديق في البوت!")
    except: pass

@bot.message_handler(func=lambda m: m.text == '🔗 ادعُ صديق')
def invite_friend(message):
    uid = str(message.chat.id)
    username = players_data.get("_state", {}).get("bot_username")
    if not username:
        try:
            username = bot.get_me().username
            players_data["_state"]["bot_username"] = username
            save_players(players_data)
        except:
            username = None
    text = ("🔗 <b>ادعُ أصدقاءك!</b>\n\n"
            "كل ما صديق يدخل البوت من رابطك، تاخد <b>20 XP</b>، وهو ياخد <b>10 XP</b> هدية ترحيب!\n\n"
            "🆔 الـID بتاعك (لو حد عايز يضيفك يدوي): <code>" + uid + "</code>\n")
    if username:
        text += "\n📎 رابط الدعوة بتاعك:\nhttps://t.me/" + username + "?start=" + uid
    bot.send_message(message.chat.id, text, parse_mode="HTML")



@bot.message_handler(func=lambda m: m.text == '🏠 إنشاء غرفة')
def choose_game(message):
    markup = types.InlineKeyboardMarkup(row_width=2)
    markup.add(
        types.InlineKeyboardButton("❌⭕ XO", callback_data="create_xo"),
        types.InlineKeyboardButton("🪨📄✂️ حجر ورقة مقص", callback_data="create_rps"),
        types.InlineKeyboardButton("❓ أسئلة عامة", callback_data="create_quiz"),
        types.InlineKeyboardButton("✅❌ صح أو خطأ", callback_data="create_tf"),
        types.InlineKeyboardButton("🔢 تخمين الرقم", callback_data="create_num"),
        types.InlineKeyboardButton("🎲 حرب النرد", callback_data="create_dice"),
        types.InlineKeyboardButton("🃏 حرب الورق", callback_data="create_cards"),
        types.InlineKeyboardButton("🔤 سلسلة الكلمات", callback_data="create_chain"),
        types.InlineKeyboardButton("🧠 لعبة الذاكرة", callback_data="create_memory"),
        types.InlineKeyboardButton("⏱️ الأسرع يجاوب", callback_data="create_speed"))
    bot.send_message(message.chat.id, "🎮 اختر نوع اللعبة:", reply_markup=markup)

@bot.callback_query_handler(func=lambda call: call.data.startswith("create_"))
def process_create(call):
    g_type = call.data.split("_")[1]
    host_id = call.message.chat.id
    _finalize_create_room(call, g_type, host_id)

def _finalize_create_room(call, g_type, host_id):
    player_name = call.from_user.first_name or "لاعب 1"
    _build_room(host_id, player_name, g_type)
    code = list(game_rooms.keys())[-1]
    try:
        bot.edit_message_text("✅ تم إنشاء غرفة " + g_type.upper() + "\n📌 الكود: " + code + "\n🏆 أول 10 نقاط يفوز!",
                              call.message.chat.id, call.message.message_id)
    except:
        bot.send_message(host_id, "✅ تم إنشاء غرفة " + g_type.upper() + "\n📌 الكود: " + code + "\n🏆 أول 10 نقاط يفوز!")

def _build_room(host_id, player_name, g_type):
    code = str(random.randint(100000, 999999))
    game_data = {
        "type": g_type, "players": [host_id],
        "board": [" "]*9, "turn": host_id,
        "msg_ids": {}, "moves": {}, "result_msg_ids": {},
        "scores": {host_id: 0},
        "names": {host_id: player_name},
        "quiz": {"question": None, "answer": None, "round": 0,
                 "answered": {}, "waiting_for": None, "current_player": None,
                 "phase": "idle", "answers": {}, "used_questions": []},
        "quiz_msg_ids": {}, "waiting_msg_ids": {}, "tournament_ended": False,
        "bet": 0, "bet_settled": False, "bet_pot_won": 0}
    game_rooms[code] = game_data

@bot.message_handler(func=lambda m: m.text == '🚪 دخول لي  لغرفة')
def join_start(message):
    msg = bot.send_message(message.chat.id, "📝  دخل كود الغرفة هنه:")
    bot.register_next_step_handler(msg, join_room)

def join_room(message):
    code = message.text
    if code not in game_rooms or len(game_rooms[code]["players"]) >= 2:
        bot.send_message(message.chat.id, "❌ كود خطأ أو الغرفة مكتملة.")
        return
    room = game_rooms[code]
    joiner_id = message.chat.id
    room["players"].append(joiner_id)
    room["scores"][joiner_id] = 0
    player_name = message.from_user.first_name or "لاعب 2"
    room["names"][joiner_id] = player_name
    for p in room["players"]:
        nuke_chat_ui(p)
    bot.send_message(room["players"][0], "✅ انضم الخصم! أنت اللاعب الأول")
    bot.send_message(room["players"][1], "✅ انضممت بنجاح! أنت اللاعب الثاني")
    first_player = room["players"][0]
    second_player = room["players"][1]
    set_chat_partners(first_player, second_player)
    room["quiz"]["current_player"] = first_player
    room["quiz"]["phase"] = "playing"
    room["quiz"]["round"] = 1
    room["quiz"]["answered"] = {}
    room["quiz"]["answers"] = {}
    room["quiz"]["used_questions"] = []
    room["tournament_ended"] = False
    g_type = room["type"]
    if g_type == "xo":
        for p in room["players"]:
            m = bot.send_message(p, "ابدأ اللعب:", reply_markup=get_xo_keyboard(room["board"], code))
            room["msg_ids"][p] = m.message_id
    elif g_type == "rps":
        for p in room["players"]:
            markup = types.InlineKeyboardMarkup(row_width=3)
            markup.add(
                types.InlineKeyboardButton("🪨", callback_data="rps_" + code + "_rock"),
                types.InlineKeyboardButton("📄", callback_data="rps_" + code + "_paper"),
                types.InlineKeyboardButton("✂️", callback_data="rps_" + code + "_scissors"))
            m = bot.send_message(p, "🎮 اختر حركتك:", reply_markup=markup)
            room["msg_ids"][p] = m.message_id
    elif g_type == "quiz":
        send_quiz_round(room, code)
    elif g_type == "tf":
        send_tf_round(room, code)
    elif g_type == "num":
        send_num_round(room, code)
    elif g_type == "memory":
        send_memory_round(room, code)
    elif g_type == "chain":
        send_chain_round(room, code)
    elif g_type == "speed":
        send_speed_round(room, code)
    elif g_type == "dice":
        for p in room["players"]:
            markup = types.InlineKeyboardMarkup()
            markup.add(types.InlineKeyboardButton("🎲 ارمي النرد", callback_data="dice_" + code + "_roll"))
            m = bot.send_message(p, "🎲 اضغط عشان ترمي النرد:", reply_markup=markup)
            room["msg_ids"][p] = m.message_id
    elif g_type == "cards":
        for p in room["players"]:
            markup = types.InlineKeyboardMarkup()
            markup.add(types.InlineKeyboardButton("🃏 اسحب ورقة", callback_data="cards_" + code + "_draw"))
            m = bot.send_message(p, "🃏 اضغط عشان تسحب ورقة:", reply_markup=markup)
            room["msg_ids"][p] = m.message_id

def send_quiz_round(room, code):
    current_player = room["quiz"]["current_player"]
    other_player = room["players"][1] if current_player == room["players"][0] else room["players"][0]
    available = [q for q in quiz_questions if q not in room["quiz"]["used_questions"]]
    if not available:
        room["quiz"]["used_questions"] = []
        available = quiz_questions
    q_data = random.choice(available)
    room["quiz"]["used_questions"].append(q_data)
    room["quiz"]["question"] = q_data["q"]
    room["quiz"]["answer"] = q_data["a"]
    room["quiz"]["answered"] = {}
    room["quiz"]["answers"] = {}
    room["quiz"]["waiting_for"] = current_player
    current_name = room["names"].get(current_player, "اللاعب 1")
    other_name = room["names"].get(other_player, "اللاعب 2")
    correct = q_data["a"]
    for p in room["players"]:
        for key in ["quiz_msg_ids", "msg_ids"]:
            if p in room.get(key, {}):
                try: bot.delete_message(p, room[key][p])
                except: pass
    # السائل (اللي مش دوره) يشوف السؤال + الإجابة الصحيحة
    m_asker = bot.send_message(other_player,
        "❓ <b>س " + str(room['quiz']['round']) + "</b>\n"
        "<b>" + q_data['q'] + "</b>\n\n"
        "✅ <b>الإجابة الصحيحة: " + correct + "</b>\n\n"
        "⏳ " + current_name + " يجاوب الآن... انتظر!",
        parse_mode="HTML")
    room["quiz_msg_ids"][other_player] = m_asker.message_id
    # المجيب (اللي دوره) يشوف السؤال بس من غير إجابة
    m_current = bot.send_message(current_player,
        "❓ <b>س " + str(room['quiz']['round']) + "</b>\n"
        "<b>" + q_data['q'] + "</b>\n\n"
        "📝 أنت اللاعب الحالي! أرسل إجابتك:",
        parse_mode="HTML")
    room["msg_ids"][current_player] = m_current.message_id

def send_tf_round(room, code):
    current_player = room["quiz"]["current_player"]
    other_player = room["players"][1] if current_player == room["players"][0] else room["players"][0]
    available = [q for q in true_false_questions if q not in room["quiz"]["used_questions"]]
    if not available:
        room["quiz"]["used_questions"] = []
        available = true_false_questions
    q_data = random.choice(available)
    room["quiz"]["used_questions"].append(q_data)
    room["quiz"]["question"] = q_data["q"]
    room["quiz"]["answer"] = q_data["a"]
    room["quiz"]["answered"] = {}
    room["quiz"]["answers"] = {}
    room["quiz"]["waiting_for"] = current_player
    current_name = room["names"].get(current_player, "اللاعب 1")
    other_name = room["names"].get(other_player, "اللاعب 2")
    correct_text = "✅ صح" if q_data["a"] else "❌ خطأ"
    for p in room["players"]:
        for key in ["quiz_msg_ids", "msg_ids"]:
            if p in room.get(key, {}):
                try: bot.delete_message(p, room[key][p])
                except: pass
    # السائل (اللي مش دوره) يشوف السؤال + الإجابة الصحيحة
    m_asker = bot.send_message(other_player,
        "❓ <b>س " + str(room['quiz']['round']) + "</b>\n"
        "<b>" + q_data['q'] + "</b>\n\n"
        "✅ <b>الإجابة الصحيحة: " + correct_text + "</b>\n\n"
        "⏳ " + current_name + " يجاوب الآن... انتظر!",
        parse_mode="HTML")
    room["quiz_msg_ids"][other_player] = m_asker.message_id
    # المجيب (اللي دوره) يشوف السؤال بس + أزرار صح/خطأ
    m_current = bot.send_message(current_player,
        "❓ <b>س " + str(room['quiz']['round']) + "</b>\n"
        "<b>" + q_data['q'] + "</b>\n\n"
        "🎯 أنت اللاعب الحالي! اختر إجابتك:",
        parse_mode="HTML", reply_markup=get_tf_markup(code))
    room["msg_ids"][current_player] = m_current.message_id

def send_num_round(room, code):
    current_player = room["quiz"]["current_player"]
    other_player = room["players"][1] if current_player == room["players"][0] else room["players"][0]
    secret = random.randint(1, 30)
    question_text = "🔢 خمن رقم من 1 إلى 30:"
    room["quiz"]["question"] = question_text
    room["quiz"]["answer"] = str(secret)
    room["quiz"]["answered"] = {}
    room["quiz"]["answers"] = {}
    room["quiz"]["waiting_for"] = current_player
    current_name = room["names"].get(current_player, "اللاعب 1")
    for p in room["players"]:
        for key in ["quiz_msg_ids", "msg_ids"]:
            if p in room.get(key, {}):
                try: bot.delete_message(p, room[key][p])
                except: pass
    m_asker = bot.send_message(other_player,
        "❓ <b>س " + str(room['quiz']['round']) + "</b>\n" + question_text + "\n\n"
        "✅ <b>الرقم السري: " + str(secret) + "</b>\n\n⏳ " + current_name + " بيخمن الآن... انتظر!",
        parse_mode="HTML")
    room["quiz_msg_ids"][other_player] = m_asker.message_id
    m_current = bot.send_message(current_player,
        "❓ <b>س " + str(room['quiz']['round']) + "</b>\n" + question_text + "\n\n"
        "📝 أنت اللاعب الحالي! أرسل رقمك:",
        parse_mode="HTML")
    room["msg_ids"][current_player] = m_current.message_id

MEMORY_WORDS = ["أحمر", "أزرق", "أصفر", "أخضر", "بنفسجي"]

def send_memory_round(room, code):
    current_player = room["quiz"]["current_player"]
    other_player = room["players"][1] if current_player == room["players"][0] else room["players"][0]
    seq = [random.choice(MEMORY_WORDS) for _ in range(4)]
    answer_text = " ".join(seq)
    room["quiz"]["question"] = "🧠 احفظ الترتيب"
    room["quiz"]["answer"] = answer_text
    room["quiz"]["answered"] = {}
    room["quiz"]["answers"] = {}
    room["quiz"]["waiting_for"] = current_player
    current_name = room["names"].get(current_player, "اللاعب 1")
    for p in room["players"]:
        for key in ["quiz_msg_ids", "msg_ids"]:
            if p in room.get(key, {}):
                try: bot.delete_message(p, room[key][p])
                except: pass
    m_asker = bot.send_message(other_player,
        "🧠 <b>س " + str(room['quiz']['round']) + "</b>\nالترتيب: <b>" + answer_text + "</b>\n\n"
        "⏳ " + current_name + " بيحفظ الترتيب الآن... انتظر!",
        parse_mode="HTML")
    room["quiz_msg_ids"][other_player] = m_asker.message_id
    m_current = bot.send_message(current_player,
        "🧠 <b>س " + str(room['quiz']['round']) + "</b>\nاحفظ الترتيب ده كويس:\n\n<b>" + answer_text + "</b>\n\n"
        "⏳ هيتمسح بعد 3 ثواني!",
        parse_mode="HTML")
    room["msg_ids"][current_player] = m_current.message_id
    msg_id = m_current.message_id

    def hide_sequence():
        try:
            bot.edit_message_text(
                "🧠 <b>س " + str(room['quiz']['round']) + "</b>\n"
                "✍️ اكتب الترتيب اللي حفظته (افصل الكلمات بمسافة):",
                current_player, msg_id, parse_mode="HTML")
        except: pass
    threading.Timer(3.0, hide_sequence).start()

def validate_chain_word(room, word):
    word = word.strip()
    if len(word) < 2:
        return False
    used = room["quiz"].get("chain_words", [])
    if word in used:
        return False
    last_letter = room["quiz"].get("chain_last_letter")
    if last_letter and word[0] != last_letter:
        return False
    used.append(word)
    room["quiz"]["chain_words"] = used
    room["quiz"]["chain_last_letter"] = word[-1]
    return True

def send_chain_round(room, code):
    current_player = room["quiz"]["current_player"]
    other_player = room["players"][1] if current_player == room["players"][0] else room["players"][0]
    last_letter = room["quiz"].get("chain_last_letter")
    if last_letter:
        question_text = "🔤 اكتب كلمة تبدأ بحرف: " + last_letter
    else:
        question_text = "🔤 اكتب أي كلمة عربية (حرفين على الأقل) لتبدأ السلسلة"
    room["quiz"]["question"] = question_text
    room["quiz"]["answer"] = None
    room["quiz"]["answered"] = {}
    room["quiz"]["answers"] = {}
    room["quiz"]["waiting_for"] = current_player
    current_name = room["names"].get(current_player, "اللاعب 1")
    for p in room["players"]:
        for key in ["quiz_msg_ids", "msg_ids"]:
            if p in room.get(key, {}):
                try: bot.delete_message(p, room[key][p])
                except: pass
    m_asker = bot.send_message(other_player,
        "🔤 <b>س " + str(room['quiz']['round']) + "</b>\n" + question_text + "\n\n"
        "⏳ " + current_name + " بيفكر الآن... انتظر!",
        parse_mode="HTML")
    room["quiz_msg_ids"][other_player] = m_asker.message_id
    m_current = bot.send_message(current_player,
        "🔤 <b>س " + str(room['quiz']['round']) + "</b>\n" + question_text + "\n\n"
        "📝 اكتب كلمتك:",
        parse_mode="HTML")
    room["msg_ids"][current_player] = m_current.message_id

def send_speed_round(room, code):
    q_data = random.choice(quiz_questions)
    room["quiz"]["question"] = q_data["q"]
    room["quiz"]["answer"] = q_data["a"]
    room["quiz"]["answered"] = {}
    room["quiz"]["answers"] = {}
    for p in room["players"]:
        for key in ["quiz_msg_ids", "msg_ids"]:
            if p in room.get(key, {}):
                try: bot.delete_message(p, room[key][p])
                except: pass
    text = ("⏱️ <b>س " + str(room['quiz']['round']) + "</b>\n<b>" + q_data['q'] + "</b>\n\n"
            "🏁 أسرع واحد يجاوب صح ياخد النقطة!")
    for p in room["players"]:
        m = bot.send_message(p, text, parse_mode="HTML")
        room["msg_ids"][p] = m.message_id

# ============================================================
#  ميزات جديدة: اللعب ضد الروبوت 🤖 + المطابقة العشوائية 🎲
#  (الكود ده منفصل تمامًا ومبيلمسش أي دالة موجودة فوق)
# ============================================================

BOT_ID = -1
BOT_NAME = "🤖 الروبوت"
RANDOM_WAIT_SECONDS = 60

bot_rooms = {}        # code -> غرفة لعب حقيقي ضد روبوت
random_waiters = []   # يوزرات مستنيين حد يتاح يلعبوا معاه بدل الروبوت
pending_random = {}   # request_id -> بيانات طلب دخول معلّق
chat_partners = {}    # user_id -> partner user_id (شات بين لاعبين حقيقيين متطابقين)
chat_blocked = set()  # يوزرات قافلين الشات
chat_state = {}       # frozenset({u1, u2}) -> آخر رسالة شات (رسالتي + النسخة المبعوتة لخصمي) عشان نمسحهم مع بعض
chat_settings_msg = {}  # user_id -> message_id بتاع بانل "إعدادات الشات" الظاهر عنده
chat_status_msg = {}    # user_id -> message_id بتاع آخر رسالة حالة (تفعيل/حظر) ظاهرة عنده

def set_chat_partners(u1, u2):
    chat_partners[u1] = u2
    chat_partners[u2] = u1

def _clear_chat_pair(u1, u2):
    """يمسح آخر جولة رسايل شات (رسالة المرسل + النسخة عند المستقبل) بين اليوزرين."""
    pair_key = frozenset((u1, u2))
    prev = chat_state.pop(pair_key, None)
    if not prev:
        return
    try: bot.delete_message(prev["sender"], prev["own_msg_id"])
    except: pass
    if prev.get("relayed_msg_id"):
        try: bot.delete_message(prev["receiver"], prev["relayed_msg_id"])
        except: pass

def clear_chat_partner(u1):
    partner = chat_partners.pop(u1, None)
    if partner is not None:
        chat_partners.pop(partner, None)
        _clear_chat_pair(u1, partner)

def nuke_chat_ui(user_id):
    """يمسح أي حاجة شات قديمة لسه فاضلة ظاهرة عند اليوزر ده (بانل إعدادات / رسالة حالة /
    رسايل شات لسه ظاهرة مع خصمه) — بننده عليها أول ما أي لعبة تبدأ عشان الصفحة تتنضف."""
    old_panel = chat_settings_msg.pop(user_id, None)
    if old_panel:
        try: bot.delete_message(user_id, old_panel)
        except: pass
    old_status = chat_status_msg.pop(user_id, None)
    if old_status:
        try: bot.delete_message(user_id, old_status)
        except: pass
    partner_id = chat_partners.get(user_id)
    if partner_id:
        _clear_chat_pair(user_id, partner_id)

def relay_chat_message(user_id, text, own_msg_id):
    """لو اليوزر عنده خصم حقيقي متطابق معاه، ابعتله الرسالة كشات.
    كل رسالة جديدة تمسح اللي قبلها (رسالتي أنا ورسالة خصمي) عند الطرفين في نفس اللحظة،
    عشان الشات يفضل رسالة واحدة بس ظاهرة وما يتكدسش."""
    partner_id = chat_partners.get(user_id)
    if not partner_id:
        return False
    if user_id in chat_blocked or partner_id in chat_blocked:
        return False
    # امسح آخر جولة رسايل كانت ظاهرة بين الاتنين (رسالتي القديمة + النسخة اللي كانت عند خصمي)
    _clear_chat_pair(user_id, partner_id)
    name = players_data.get(str(user_id), {}).get("name") or "لاعب"
    relayed_msg_id = None
    try:
        m = bot.send_message(partner_id, "💬 <b>" + name + "</b>: " + text, parse_mode="HTML")
        relayed_msg_id = m.message_id
    except:
        pass
    chat_state[frozenset((user_id, partner_id))] = {
        "sender": user_id, "receiver": partner_id,
        "own_msg_id": own_msg_id, "relayed_msg_id": relayed_msg_id}
    return True

BOT_BUTTON_GAMES = [
    ("❌⭕ XO", "bot_xo"),
    ("🪨📄✂️ حجر ورقة مقص", "bot_rps"),
    ("✅❌ صح أو خطأ", "bot_tf"),
    ("🎲 حرب النرد", "bot_dice"),
    ("🃏 حرب الورق", "bot_cards")]

@bot.message_handler(func=lambda m: m.text == '🤖 لعب ضد الروبوت')
def choose_bot_game(message):
    markup = types.InlineKeyboardMarkup(row_width=2)
    for label, cb in BOT_BUTTON_GAMES:
        markup.add(types.InlineKeyboardButton(label, callback_data=cb))
    bot.send_message(message.chat.id,
        "🤖 اختر اللعبة إللي عايز تلعبها ضد الروبوت:\n\n"
        "ℹ️ ملحوظة: باقي الألعاب (الأسئلة العامة، تخمين الرقم، سلسلة الكلمات، "
        "الذاكرة والأسرع يجاوب) قريبًا هتتاح ضد الروبوت.",
        reply_markup=markup)

@bot.message_handler(func=lambda m: m.text == '⚙️ إعدادات الشات')
def chat_settings(message):
    user_id = message.chat.id
    # لو فيه بانل قديم أو رسالة حالة قديمة ظاهرين، امسحهم الأول
    old_panel = chat_settings_msg.pop(user_id, None)
    if old_panel:
        try: bot.delete_message(user_id, old_panel)
        except: pass
    old_status = chat_status_msg.pop(user_id, None)
    if old_status:
        try: bot.delete_message(user_id, old_status)
        except: pass
    status = "🔇 مقفول حاليًا" if user_id in chat_blocked else "🔊 شغال حاليًا"
    markup = types.InlineKeyboardMarkup(row_width=1)
    markup.add(
        types.InlineKeyboardButton("🔇 حظر الشات", callback_data="chatset_block"),
        types.InlineKeyboardButton("🔊 تفعيل الشات", callback_data="chatset_enable"))
    m = bot.send_message(message.chat.id,
        "⚙️ <b>إعدادات الشات</b>\n\nالحالة الحالية: " + status + "\n\nاختر:",
        parse_mode="HTML", reply_markup=markup)
    chat_settings_msg[user_id] = m.message_id

@bot.callback_query_handler(func=lambda call: call.data in ("chatset_block", "chatset_enable"))
def handle_chat_settings(call):
    user_id = call.message.chat.id
    # امسح بانل الإعدادات نفسه فور الضغط
    try: bot.delete_message(user_id, call.message.message_id)
    except: pass
    chat_settings_msg.pop(user_id, None)
    # امسح رسالة الحالة القديمة (اللي بتقول الشات مفتوح ولا مقفول) قبل ما نبعت الجديدة
    old_status = chat_status_msg.pop(user_id, None)
    if old_status:
        try: bot.delete_message(user_id, old_status)
        except: pass
    if call.data == "chatset_block":
        chat_blocked.add(user_id)
        partner_id = chat_partners.get(user_id)
        if partner_id:
            _clear_chat_pair(user_id, partner_id)
        bot.answer_callback_query(call.id, "✅ تم حظر الشات!")
        m = bot.send_message(user_id, "🔇 <b>تم إيقاف الشات مع الخصم.</b>", parse_mode="HTML")
    else:
        chat_blocked.discard(user_id)
        bot.answer_callback_query(call.id, "✅ تم تفعيل الشات!")
        m = bot.send_message(user_id, "🔊 <b>تم تفعيل الشات مع الخصم.</b>", parse_mode="HTML")
    chat_status_msg[user_id] = m.message_id

    def auto_delete_status(uid=user_id, msg_id=m.message_id):
        # امسحها لو لسه هي نفسها الظاهرة (يعني محدش فتح إعدادات تانية أو بدأ لعبة جديدة نضفتها)
        if chat_status_msg.get(uid) == msg_id:
            try: bot.delete_message(uid, msg_id)
            except: pass
            chat_status_msg.pop(uid, None)
    threading.Timer(5.0, auto_delete_status).start()

def make_bot_room(g_type, human_id, human_name):
    code = "B" + str(random.randint(100000, 999999))
    bot_rooms[code] = {
        "type": g_type, "human_id": human_id, "human_name": human_name,
        "board": [" "] * 9, "turn": human_id,
        "human_score": 0, "bot_score": 0,
        "msg_id": None, "moves": {}, "tournament_ended": False,
        "waiting_replacement": False}
    return code

def get_bot_xo_keyboard(room, code, win_line=None):
    markup = types.InlineKeyboardMarkup(row_width=3)
    buttons = []
    win_line = win_line or []
    board = room["board"]
    for i in range(9):
        if i in win_line:
            text = "✅" if board[i] == "X" else "🟢"
        elif board[i] == "X": text = "🔴"
        elif board[i] == "O": text = "🔵"
        else: text = "⬜"
        buttons.append(types.InlineKeyboardButton(text, callback_data="bxo_" + code + "_" + str(i)))
    markup.add(*buttons)
    return markup

def bot_pick_xo_move(board, bot_symbol, human_symbol):
    empties = [i for i, v in enumerate(board) if v == " "]
    for i in empties:
        test = board[:]; test[i] = bot_symbol
        if check_winner(test) == bot_symbol:
            return i
    for i in empties:
        test = board[:]; test[i] = human_symbol
        if check_winner(test) == human_symbol:
            return i
    if 4 in empties:
        return 4
    corners = [c for c in (0, 2, 6, 8) if c in empties]
    if corners:
        return random.choice(corners)
    return random.choice(empties)

RPS_MOVES_MAP = {"rock": "حجر 🪨", "paper": "ورقة 📄", "scissors": "مقص ✂️"}

def rps_winner(m1, m2):
    if m1 == m2: return "tie"
    beats = {"rock": "scissors", "paper": "rock", "scissors": "paper"}
    return "p1" if beats[m1] == m2 else "p2"

def send_bot_tf_round(room, code):
    q_data = random.choice(true_false_questions)
    room["tf_answer"] = q_data["a"]
    room["tf_question"] = q_data["q"]
    markup = types.InlineKeyboardMarkup(row_width=2)
    markup.add(
        types.InlineKeyboardButton("✅ صح", callback_data="btf_" + code + "_true"),
        types.InlineKeyboardButton("❌ خطأ", callback_data="btf_" + code + "_false"))
    m = bot.send_message(room["human_id"], "❓ <b>" + q_data["q"] + "</b>\n\n🎯 اختر إجابتك:",
                          parse_mode="HTML", reply_markup=markup)
    room["msg_id"] = m.message_id

def finish_bot_tournament_if_needed(room, human_id):
    if not (room["human_score"] >= MAX_SCORE or room["bot_score"] >= MAX_SCORE):
        return False
    room["tournament_ended"] = True
    uid = str(human_id)
    if uid not in players_data:
        players_data[uid] = {"name": room["human_name"], "xp": 0, "wins": 0, "losses": 0,
                              "draws": 0, "games_played": 0, "win_streak": 0, "best_streak": 0}
    if room["human_score"] > room["bot_score"]:
        players_data[uid]["xp"] = players_data[uid].get("xp", 0) + TOURNAMENT_WIN_XP
        players_data[uid]["wins"] = players_data[uid].get("wins", 0) + 1
        players_data[uid]["win_streak"] = players_data[uid].get("win_streak", 0) + 1
        if players_data[uid]["win_streak"] > players_data[uid].get("best_streak", 0):
            players_data[uid]["best_streak"] = players_data[uid]["win_streak"]
    else:
        players_data[uid]["losses"] = players_data[uid].get("losses", 0) + 1
        players_data[uid]["win_streak"] = 0
    players_data[uid]["games_played"] = players_data[uid].get("games_played", 0) + 1
    save_players(players_data)
    return True

@bot.callback_query_handler(func=lambda call: call.data in ("bot_xo", "bot_rps", "bot_tf", "bot_dice", "bot_cards"))
def start_bot_room(call):
    g_type = call.data.split("_")[1]
    human_id = call.message.chat.id
    human_name = call.from_user.first_name or "لاعب"
    nuke_chat_ui(human_id)
    code = make_bot_room(g_type, human_id, human_name)
    room = bot_rooms[code]
    try:
        bot.edit_message_text("✅ بدأت لعبة " + g_type.upper() + " ضد " + BOT_NAME + "\n🏆 أول 10 نقاط يفوز!",
                              call.message.chat.id, call.message.message_id)
    except: pass
    if g_type == "xo":
        m = bot.send_message(human_id, "ابدأ اللعب ضد " + BOT_NAME + ":", reply_markup=get_bot_xo_keyboard(room, code))
        room["msg_id"] = m.message_id
    elif g_type == "rps":
        markup = types.InlineKeyboardMarkup(row_width=3)
        markup.add(
            types.InlineKeyboardButton("🪨", callback_data="brps_" + code + "_rock"),
            types.InlineKeyboardButton("📄", callback_data="brps_" + code + "_paper"),
            types.InlineKeyboardButton("✂️", callback_data="brps_" + code + "_scissors"))
        m = bot.send_message(human_id, "🎮 اختر حركتك ضد " + BOT_NAME + ":", reply_markup=markup)
        room["msg_id"] = m.message_id
    elif g_type == "tf":
        send_bot_tf_round(room, code)
    elif g_type == "dice":
        markup = types.InlineKeyboardMarkup()
        markup.add(types.InlineKeyboardButton("🎲 ارمي النرد", callback_data="bdice_" + code + "_roll"))
        m = bot.send_message(human_id, "🎲 اضغط عشان ترمي النرد ضد " + BOT_NAME + ":", reply_markup=markup)
        room["msg_id"] = m.message_id
    elif g_type == "cards":
        markup = types.InlineKeyboardMarkup()
        markup.add(types.InlineKeyboardButton("🃏 اسحب ورقة", callback_data="bcards_" + code + "_draw"))
        m = bot.send_message(human_id, "🃏 اضغط عشان تسحب ورقة ضد " + BOT_NAME + ":", reply_markup=markup)
        room["msg_id"] = m.message_id
    check_random_waiters_for_room(code)

@bot.callback_query_handler(func=lambda call: call.data.startswith("bxo_"))
def handle_bot_xo_click(call):
    _, code, pos = call.data.split("_")
    pos = int(pos)
    room = bot_rooms.get(code)
    if not room:
        bot.answer_callback_query(call.id, "⚠️ الغرفة غير موجودة!")
        return
    if room.get("tournament_ended", False):
        bot.answer_callback_query(call.id, "🏆 انتهت البطولة! اضغط 'جولة جديدة'.")
        return
    if room["turn"] != room["human_id"]:
        bot.answer_callback_query(call.id, "⚠️ ليس دورك!")
        return
    if room["board"][pos] != " ":
        bot.answer_callback_query(call.id, "⚠️ المربع مش فاضي!")
        return
    room["board"][pos] = "X"
    bot.answer_callback_query(call.id, "✅ حطيت X!")
    winner = check_winner(room["board"])
    if winner:
        finish_bot_xo(room, code, winner)
        return
    room["turn"] = BOT_ID
    try:
        bot.edit_message_reply_markup(room["human_id"], room["msg_id"], reply_markup=get_bot_xo_keyboard(room, code))
    except: pass

    def bot_move():
        move = bot_pick_xo_move(room["board"], "O", "X")
        room["board"][move] = "O"
        w = check_winner(room["board"])
        if w:
            finish_bot_xo(room, code, w)
        else:
            room["turn"] = room["human_id"]
            try:
                bot.edit_message_reply_markup(room["human_id"], room["msg_id"], reply_markup=get_bot_xo_keyboard(room, code))
            except: pass
    threading.Timer(1.2, bot_move).start()

def finish_bot_xo(room, code, winner):
    win_line = get_win_line(room["board"]) if winner != "tie" else None
    try:
        bot.edit_message_reply_markup(room["human_id"], room["msg_id"], reply_markup=get_bot_xo_keyboard(room, code, win_line))
    except: pass
    human_id = room["human_id"]
    if winner == "tie":
        text = ("🤝 <b>تعادل!</b>\n\n📊 النتيجة:\n🔴 " + room["human_name"] + ": " + str(room["human_score"]) +
                "/10\n🔵 " + BOT_NAME + ": " + str(room["bot_score"]) + "/10")
    else:
        if winner == "X":
            room["human_score"] += 1
            msg = "🏆 مبروك! كسبت الجولة ضد " + BOT_NAME
        else:
            room["bot_score"] += 1
            msg = "😅 " + BOT_NAME + " كسب الجولة دي!"
        text = (msg + "\n\n📊 النتيجة:\n🔴 " + room["human_name"] + ": " + str(room["human_score"]) +
                "/10\n🔵 " + BOT_NAME + ": " + str(room["bot_score"]) + "/10")
    markup = types.InlineKeyboardMarkup()
    markup.add(types.InlineKeyboardButton("🔄 جولة جديدة", callback_data="bresetxo_" + code))
    if finish_bot_tournament_if_needed(room, human_id):
        text += "\n\n🎊 انتهت البطولة ضد " + BOT_NAME + "!"
    bot.send_message(human_id, text, parse_mode="HTML", reply_markup=markup)

@bot.callback_query_handler(func=lambda call: call.data.startswith("bresetxo_"))
def reset_bot_xo(call):
    code = call.data.split("_")[1]
    room = bot_rooms.get(code)
    if not room:
        bot.answer_callback_query(call.id, "❌ الغرفة غير موجودة!")
        return
    if room.get("tournament_ended", False):
        room["human_score"] = 0; room["bot_score"] = 0; room["tournament_ended"] = False
    room["board"] = [" "] * 9
    room["turn"] = room["human_id"]
    m = bot.send_message(room["human_id"], "🔄 جولة جديدة ضد " + BOT_NAME + ":", reply_markup=get_bot_xo_keyboard(room, code))
    room["msg_id"] = m.message_id
    bot.answer_callback_query(call.id, "✅ جولة جديدة!")

@bot.callback_query_handler(func=lambda call: call.data.startswith("brps_"))
def handle_bot_rps(call):
    _, code, move = call.data.split("_")
    room = bot_rooms.get(code)
    if not room:
        bot.answer_callback_query(call.id, "❌ الغرفة غير موجودة!")
        return
    if room.get("tournament_ended", False):
        bot.answer_callback_query(call.id, "🏆 انتهت البطولة! اضغط 'جولة جديدة'.")
        return
    bmove = random.choice(["rock", "paper", "scissors"])
    result = rps_winner(move, bmove)
    bot.answer_callback_query(call.id, "✅ تم!")
    if result == "p1":
        room["human_score"] += 1
        res = "🎉 كسبت الجولة!"
    elif result == "p2":
        room["bot_score"] += 1
        res = "😅 " + BOT_NAME + " كسب الجولة!"
    else:
        res = "🤝 تعادل!"
    markup = types.InlineKeyboardMarkup()
    markup.add(types.InlineKeyboardButton("🔄 جولة جديدة", callback_data="bresetrps_" + code))
    text = ("🏁 " + res + "\n\n👤 أنت: " + RPS_MOVES_MAP[move] + "\n🤖 " + BOT_NAME + ": " + RPS_MOVES_MAP[bmove] +
            "\n\n📊 النتيجة:\n🔴 " + room["human_name"] + ": " + str(room["human_score"]) + "/10\n🔵 " +
            BOT_NAME + ": " + str(room["bot_score"]) + "/10")
    if finish_bot_tournament_if_needed(room, room["human_id"]):
        text += "\n\n🎊 انتهت البطولة ضد " + BOT_NAME + "!"
    bot.send_message(room["human_id"], text, parse_mode="HTML", reply_markup=markup)

@bot.callback_query_handler(func=lambda call: call.data.startswith("bresetrps_"))
def reset_bot_rps(call):
    code = call.data.split("_")[1]
    room = bot_rooms.get(code)
    if not room:
        bot.answer_callback_query(call.id, "❌ الغرفة غير موجودة!")
        return
    if room.get("tournament_ended", False):
        room["human_score"] = 0; room["bot_score"] = 0; room["tournament_ended"] = False
    markup = types.InlineKeyboardMarkup(row_width=3)
    markup.add(
        types.InlineKeyboardButton("🪨", callback_data="brps_" + code + "_rock"),
        types.InlineKeyboardButton("📄", callback_data="brps_" + code + "_paper"),
        types.InlineKeyboardButton("✂️", callback_data="brps_" + code + "_scissors"))
    bot.send_message(room["human_id"], "🔄 جولة جديدة ضد " + BOT_NAME + ":", reply_markup=markup)
    bot.answer_callback_query(call.id, "✅ تم!")

@bot.callback_query_handler(func=lambda call: call.data.startswith("bdice_"))
def handle_bot_dice(call):
    code = call.data.split("_")[1]
    room = bot_rooms.get(code)
    if not room:
        bot.answer_callback_query(call.id, "❌ الغرفة غير موجودة!")
        return
    if room.get("tournament_ended", False):
        bot.answer_callback_query(call.id, "🏆 انتهت البطولة! اضغط 'جولة جديدة'.")
        return
    human_roll = random.randint(1, 6)
    bot_roll = random.randint(1, 6)
    bot.answer_callback_query(call.id, "🎲 رميت: " + str(human_roll))
    if human_roll > bot_roll:
        room["human_score"] += 1
        res = "🎉 كسبت الجولة!"
    elif bot_roll > human_roll:
        room["bot_score"] += 1
        res = "😅 " + BOT_NAME + " كسب الجولة!"
    else:
        res = "🤝 تعادل!"
    markup = types.InlineKeyboardMarkup()
    markup.add(types.InlineKeyboardButton("🔄 جولة جديدة", callback_data="bresetdice_" + code))
    text = ("🏁 " + res + "\n\n🎲 أنت: " + str(human_roll) + "\n🎲 " + BOT_NAME + ": " + str(bot_roll) +
            "\n\n📊 النتيجة:\n🔴 " + room["human_name"] + ": " + str(room["human_score"]) + "/10\n🔵 " +
            BOT_NAME + ": " + str(room["bot_score"]) + "/10")
    if finish_bot_tournament_if_needed(room, room["human_id"]):
        text += "\n\n🎊 انتهت البطولة ضد " + BOT_NAME + "!"
    bot.send_message(room["human_id"], text, parse_mode="HTML", reply_markup=markup)

@bot.callback_query_handler(func=lambda call: call.data.startswith("bresetdice_"))
def reset_bot_dice(call):
    code = call.data.split("_")[1]
    room = bot_rooms.get(code)
    if not room:
        bot.answer_callback_query(call.id, "❌ الغرفة غير موجودة!")
        return
    if room.get("tournament_ended", False):
        room["human_score"] = 0; room["bot_score"] = 0; room["tournament_ended"] = False
    markup = types.InlineKeyboardMarkup()
    markup.add(types.InlineKeyboardButton("🎲 ارمي النرد", callback_data="bdice_" + code + "_roll"))
    bot.send_message(room["human_id"], "🔄 جولة جديدة ضد " + BOT_NAME + ":", reply_markup=markup)
    bot.answer_callback_query(call.id, "✅ تم!")

@bot.callback_query_handler(func=lambda call: call.data.startswith("bcards_"))
def handle_bot_cards(call):
    code = call.data.split("_")[1]
    room = bot_rooms.get(code)
    if not room:
        bot.answer_callback_query(call.id, "❌ الغرفة غير موجودة!")
        return
    if room.get("tournament_ended", False):
        bot.answer_callback_query(call.id, "🏆 انتهت البطولة! اضغط 'جولة جديدة'.")
        return
    human_card = random.randint(1, 13)
    bot_card = random.randint(1, 13)
    bot.answer_callback_query(call.id, "🃏 ورقتك: " + card_label(human_card))
    if human_card > bot_card:
        room["human_score"] += 1
        res = "🎉 كسبت الجولة!"
    elif bot_card > human_card:
        room["bot_score"] += 1
        res = "😅 " + BOT_NAME + " كسب الجولة!"
    else:
        res = "🤝 تعادل!"
    markup = types.InlineKeyboardMarkup()
    markup.add(types.InlineKeyboardButton("🔄 جولة جديدة", callback_data="bresetcards_" + code))
    text = ("🏁 " + res + "\n\n🃏 أنت: " + card_label(human_card) + "\n🃏 " + BOT_NAME + ": " + card_label(bot_card) +
            "\n\n📊 النتيجة:\n🔴 " + room["human_name"] + ": " + str(room["human_score"]) + "/10\n🔵 " +
            BOT_NAME + ": " + str(room["bot_score"]) + "/10")
    if finish_bot_tournament_if_needed(room, room["human_id"]):
        text += "\n\n🎊 انتهت البطولة ضد " + BOT_NAME + "!"
    bot.send_message(room["human_id"], text, parse_mode="HTML", reply_markup=markup)

@bot.callback_query_handler(func=lambda call: call.data.startswith("bresetcards_"))
def reset_bot_cards(call):
    code = call.data.split("_")[1]
    room = bot_rooms.get(code)
    if not room:
        bot.answer_callback_query(call.id, "❌ الغرفة غير موجودة!")
        return
    if room.get("tournament_ended", False):
        room["human_score"] = 0; room["bot_score"] = 0; room["tournament_ended"] = False
    markup = types.InlineKeyboardMarkup()
    markup.add(types.InlineKeyboardButton("🃏 اسحب ورقة", callback_data="bcards_" + code + "_draw"))
    bot.send_message(room["human_id"], "🔄 جولة جديدة ضد " + BOT_NAME + ":", reply_markup=markup)
    bot.answer_callback_query(call.id, "✅ تم!")

@bot.callback_query_handler(func=lambda call: call.data.startswith("btf_"))
def handle_bot_tf(call):
    parts = call.data.split("_")
    code = parts[1]; answer = parts[2]
    room = bot_rooms.get(code)
    if not room:
        bot.answer_callback_query(call.id, "❌ الغرفة غير موجودة!")
        return
    if room.get("tournament_ended", False):
        bot.answer_callback_query(call.id, "🏆 انتهت البطولة! اضغط 'جولة جديدة'.")
        return
    user_answer = (answer == "true")
    correct = room.get("tf_answer")
    is_correct = (user_answer == correct)
    bot.answer_callback_query(call.id, "✅ تم!")
    if is_correct:
        room["human_score"] += 1
        res = "✅ صح! +1"
    else:
        room["bot_score"] += 1
        res = "❌ غلط! +1 لـ " + BOT_NAME
    markup = types.InlineKeyboardMarkup()
    markup.add(types.InlineKeyboardButton("🔄 سؤال جديد", callback_data="bresettf_" + code))
    text = ("🏁 " + res + "\n\n❓ " + room.get("tf_question", "") + "\n✅ الإجابة الصحيحة: " +
            ("صح" if correct else "خطأ") + "\n\n📊 النتيجة:\n🔴 " + room["human_name"] + ": " +
            str(room["human_score"]) + "/10\n🔵 " + BOT_NAME + ": " + str(room["bot_score"]) + "/10")
    if finish_bot_tournament_if_needed(room, room["human_id"]):
        text += "\n\n🎊 انتهت البطولة ضد " + BOT_NAME + "!"
    bot.send_message(room["human_id"], text, parse_mode="HTML", reply_markup=markup)

@bot.callback_query_handler(func=lambda call: call.data.startswith("bresettf_"))
def reset_bot_tf(call):
    code = call.data.split("_")[1]
    room = bot_rooms.get(code)
    if not room:
        bot.answer_callback_query(call.id, "❌ الغرفة غير موجودة!")
        return
    if room.get("tournament_ended", False):
        room["human_score"] = 0; room["bot_score"] = 0; room["tournament_ended"] = False
    send_bot_tf_round(room, code)
    bot.answer_callback_query(call.id, "✅ تم!")

# ---------------- المطابقة العشوائية مع لاعبين حقيقيين ----------------

@bot.message_handler(func=lambda m: m.text == '🎲 لعب عشوائي')
def random_match(message):
    requester_id = message.chat.id
    requester_name = message.from_user.first_name or "لاعب"
    send_match_request(requester_id, requester_name, set())

def find_match_candidate(exclude_id, tried):
    """يدور على حد يتاح يتطابق مع اللاعب: أولاً حد بيلعب ضد الروبوت،
    وبعدين أي حد تاني مستني ماتش عشوائي (مش لازم يكون بيلعب مع الروبوت).
    بيستبعد أي حد رفض أو محدش رد منه قبل كده (tried) عشان مايرجعش يسأله تاني."""
    for code, room in bot_rooms.items():
        human_id = room["human_id"]
        if human_id == exclude_id: continue
        if human_id in tried: continue
        if room.get("waiting_replacement"): continue
        return ("bot_room", code, human_id)
    for uid in random_waiters:
        if uid == exclude_id: continue
        if uid in tried: continue
        return ("waiter", None, uid)
    return None

def check_random_waiters_for_room(code):
    while random_waiters:
        waiter_id = random_waiters.pop(0)
        room = bot_rooms.get(code)
        if not room or room.get("waiting_replacement"): break
        if waiter_id == room["human_id"]: continue
        waiter_name = players_data.get(str(waiter_id), {}).get("name", "لاعب")
        _create_pending_request("bot_room", code, room["human_id"], waiter_id, waiter_name, set())
        break

def send_match_request(requester_id, requester_name, tried=None):
    tried = tried or set()
    candidate = find_match_candidate(requester_id, tried)
    if not candidate:
        if requester_id not in random_waiters:
            random_waiters.append(requester_id)
        bot.send_message(requester_id, "⏳ مفيش حد متاح دلوقتي، هنبلغك أول ما حد يتاح!")
        return
    source, code, target_id = candidate
    _create_pending_request(source, code, target_id, requester_id, requester_name, tried)

def _create_pending_request(source, code, target_id, requester_id, requester_name, tried):
    if source == "bot_room":
        room = bot_rooms.get(code)
        if not room:
            send_match_request(requester_id, requester_name, tried)
            return
        room["waiting_replacement"] = True
    else:
        if target_id in random_waiters:
            random_waiters.remove(target_id)

    request_id = str(random.randint(100000, 999999))
    markup = types.InlineKeyboardMarkup(row_width=2)
    markup.add(
        types.InlineKeyboardButton("✅ قبول", callback_data="acceptrandom_" + request_id),
        types.InlineKeyboardButton("❌ رفض", callback_data="rejectrandom_" + request_id))
    if source == "bot_room":
        text = "👤 <b>" + requester_name + "</b> عايز يدخل يلعب معاك بدل " + BOT_NAME + "!\nتقبل ولا لأ؟"
    else:
        text = "👤 <b>" + requester_name + "</b> عايز يلعب معاك! تقبل ولا لأ؟"
    m = bot.send_message(target_id, text, parse_mode="HTML", reply_markup=markup)
    pending_random[request_id] = {
        "source": source, "code": code, "target_id": target_id,
        "requester_id": requester_id, "requester_name": requester_name,
        "msg_id": m.message_id, "tried": tried}

    def timeout_check():
        req = pending_random.get(request_id)
        if not req: return
        pending_random.pop(request_id, None)
        try: bot.delete_message(req["target_id"], req["msg_id"])
        except: pass
        if req["source"] == "bot_room":
            r = bot_rooms.get(req["code"])
            if r: r["waiting_replacement"] = False
        else:
            if req["target_id"] not in random_waiters:
                random_waiters.append(req["target_id"])
        bot.send_message(req["requester_id"], "⌛ محدش رد على طلبك خلال الوقت المحدد، هندور على حد تاني.")
        new_tried = set(req["tried"])
        new_tried.add(req["target_id"])
        send_match_request(req["requester_id"], req["requester_name"], new_tried)
    threading.Timer(RANDOM_WAIT_SECONDS, timeout_check).start()

@bot.callback_query_handler(func=lambda call: call.data.startswith("acceptrandom_"))
def accept_random(call):
    request_id = call.data.split("_")[1]
    req = pending_random.pop(request_id, None)
    if not req:
        bot.answer_callback_query(call.id, "⌛ انتهى وقت الطلب!")
        return
    try: bot.delete_message(req["target_id"], req["msg_id"])
    except: pass
    bot.answer_callback_query(call.id, "✅ تم القبول!")
    if req["source"] == "bot_room":
        room = bot_rooms.pop(req["code"], None)
        if not room:
            bot.send_message(req["requester_id"], "❌ اللعبة غير موجودة، هندور على حد تاني.")
            send_match_request(req["requester_id"], req["requester_name"], req["tried"])
            return
        convert_bot_room_to_real_room(room, req["requester_id"], req["requester_name"])
    else:
        acceptor_id = req["target_id"]
        acceptor_name = players_data.get(str(acceptor_id), {}).get("name") or call.from_user.first_name or "لاعب"
        create_direct_real_room(req["requester_id"], req["requester_name"], acceptor_id, acceptor_name)

@bot.callback_query_handler(func=lambda call: call.data.startswith("rejectrandom_"))
def reject_random(call):
    request_id = call.data.split("_")[1]
    req = pending_random.pop(request_id, None)
    bot.answer_callback_query(call.id, "✅ تم الرفض!")
    if not req: return
    try: bot.delete_message(req["target_id"], req["msg_id"])
    except: pass
    if req["source"] == "bot_room":
        r = bot_rooms.get(req["code"])
        if r: r["waiting_replacement"] = False
    else:
        if req["target_id"] not in random_waiters:
            random_waiters.append(req["target_id"])
    bot.send_message(req["requester_id"], "❌ الطلب اتترفض، هندور على حد تاني.")
    new_tried = set(req["tried"])
    new_tried.add(req["target_id"])
    send_match_request(req["requester_id"], req["requester_name"], new_tried)

def convert_bot_room_to_real_room(bot_room, new_player_id, new_player_name):
    code = str(random.randint(100000, 999999))
    g_type = bot_room["type"]
    human_id = bot_room["human_id"]
    human_name = bot_room["human_name"]
    game_data = {
        "type": g_type, "players": [human_id, new_player_id],
        "board": [" "] * 9, "turn": human_id,
        "msg_ids": {}, "moves": {}, "result_msg_ids": {},
        "scores": {human_id: 0, new_player_id: 0},
        "names": {human_id: human_name, new_player_id: new_player_name},
        "quiz": {"question": None, "answer": None, "round": 1,
                 "answered": {}, "waiting_for": None, "current_player": human_id,
                 "phase": "playing", "answers": {}, "used_questions": []},
        "quiz_msg_ids": {}, "waiting_msg_ids": {}, "tournament_ended": False,
        "bet": 0, "bet_settled": False, "bet_pot_won": 0}
    game_rooms[code] = game_data
    room = game_rooms[code]
    set_chat_partners(human_id, new_player_id)
    for p in room["players"]:
        nuke_chat_ui(p)
        uid = str(p)
        if uid not in players_data:
            players_data[uid] = {"name": room["names"][p], "xp": 0, "wins": 0, "losses": 0,
                                  "draws": 0, "games_played": 0, "win_streak": 0, "best_streak": 0}
    save_players(players_data)
    bot.send_message(human_id, "🎮 " + new_player_name + " دخل يلعب معاك! بدأت جولة جديدة (0-0) 🆚")
    bot.send_message(new_player_id, "✅ دخلت اللعبة! أنت بتلعب دلوقتي ضد " + human_name + " 🆚")
    if g_type == "xo":
        for p in room["players"]:
            m = bot.send_message(p, "ابدأ اللعب:", reply_markup=get_xo_keyboard(room["board"], code))
            room["msg_ids"][p] = m.message_id
    elif g_type == "rps":
        for p in room["players"]:
            markup = types.InlineKeyboardMarkup(row_width=3)
            markup.add(
                types.InlineKeyboardButton("🪨", callback_data="rps_" + code + "_rock"),
                types.InlineKeyboardButton("📄", callback_data="rps_" + code + "_paper"),
                types.InlineKeyboardButton("✂️", callback_data="rps_" + code + "_scissors"))
            m = bot.send_message(p, "🎮 اختر حركتك:", reply_markup=markup)
            room["msg_ids"][p] = m.message_id
    elif g_type == "tf":
        send_tf_round(room, code)
    elif g_type == "dice":
        for p in room["players"]:
            markup = types.InlineKeyboardMarkup()
            markup.add(types.InlineKeyboardButton("🎲 ارمي النرد", callback_data="dice_" + code + "_roll"))
            m = bot.send_message(p, "🎲 اضغط عشان ترمي النرد:", reply_markup=markup)
            room["msg_ids"][p] = m.message_id
    elif g_type == "cards":
        for p in room["players"]:
            markup = types.InlineKeyboardMarkup()
            markup.add(types.InlineKeyboardButton("🃏 اسحب ورقة", callback_data="cards_" + code + "_draw"))
            m = bot.send_message(p, "🃏 اضغط عشان تسحب ورقة:", reply_markup=markup)
            room["msg_ids"][p] = m.message_id

def create_direct_real_room(player_a_id, player_a_name, player_b_id, player_b_name, g_type="xo"):
    """يعمل غرفة حقيقية مباشرة بين لاعبين اتطابقوا وهما مستنيين (مش بيلعبوا ضد الروبوت)."""
    code = str(random.randint(100000, 999999))
    game_data = {
        "type": g_type, "players": [player_a_id, player_b_id],
        "board": [" "] * 9, "turn": player_a_id,
        "msg_ids": {}, "moves": {}, "result_msg_ids": {},
        "scores": {player_a_id: 0, player_b_id: 0},
        "names": {player_a_id: player_a_name, player_b_id: player_b_name},
        "quiz": {"question": None, "answer": None, "round": 1,
                 "answered": {}, "waiting_for": None, "current_player": player_a_id,
                 "phase": "playing", "answers": {}, "used_questions": []},
        "quiz_msg_ids": {}, "waiting_msg_ids": {}, "tournament_ended": False,
        "bet": 0, "bet_settled": False, "bet_pot_won": 0}
    game_rooms[code] = game_data
    room = game_rooms[code]
    set_chat_partners(player_a_id, player_b_id)
    for p in room["players"]:
        nuke_chat_ui(p)
        uid = str(p)
        if uid not in players_data:
            players_data[uid] = {"name": room["names"][p], "xp": 0, "wins": 0, "losses": 0,
                                  "draws": 0, "games_played": 0, "win_streak": 0, "best_streak": 0}
    save_players(players_data)
    bot.send_message(player_a_id, "🎮 " + player_b_name + " قبل يلعب معاك! بدأتوا XO 🆚")
    bot.send_message(player_b_id, "✅ دخلت اللعبة! أنت بتلعب XO دلوقتي ضد " + player_a_name + " 🆚")
    for p in room["players"]:
        m = bot.send_message(p, "ابدأ اللعب:", reply_markup=get_xo_keyboard(room["board"], code))
        room["msg_ids"][p] = m.message_id

# ============================================================
#              نهاية الكود الجديد - الكود الأصلي زي ما هو
# ============================================================

@bot.message_handler(func=lambda m: True)
def handle_text_answer(message):
    user_id = message.chat.id
    user_room = None
    user_room_code = None
    text_types = ("quiz", "num", "memory", "chain", "speed")
    for code, room in game_rooms.items():
        if user_id not in room.get("players", []): continue
        if len(room.get("players", [])) != 2: continue
        if room.get("type", "") not in text_types: continue
        user_room = room
        user_room_code = code
        break

    if user_room:
        room = user_room
        code = user_room_code
        g_type = room["type"]
        if not room.get("tournament_ended", False) and room["quiz"].get("phase") == "playing":
            if g_type == "speed":
                handle_speed_answer(room, code, user_id, message.text)
                return

            current_player = room["quiz"].get("current_player")
            if (current_player is not None and user_id == current_player
                    and user_id not in room["quiz"].get("answered", {})):
                user_answer = message.text.strip()
                if g_type == "chain":
                    is_correct = validate_chain_word(room, user_answer)
                    correct_display = "✅ كلمة صحيحة!" if is_correct else "❌ كلمة غير صالحة (لازم تبدأ بالحرف الصح وما تكونش مكررة)"
                else:
                    correct_answer = room["quiz"]["answer"]
                    is_correct = user_answer.strip().lower() == str(correct_answer).strip().lower()
                    correct_display = "✅ " + str(correct_answer)
                room["quiz"]["answered"][user_id] = True
                room["quiz"]["answers"][user_id] = user_answer
                other_player = room["players"][1] if current_player == room["players"][0] else room["players"][0]
                current_name = room["names"].get(current_player, "اللاعب الحالي")
                other_name = room["names"].get(other_player, "اللاعب التاني")
                if is_correct:
                    room["scores"][current_player] = room["scores"].get(current_player, 0) + 1
                    res_msg = "✅ صح! " + current_name + " +1"
                    uid = str(current_player)
                    if uid not in players_data:
                        players_data[uid] = {"name": current_name, "xp": 0, "wins": 0, "losses": 0, "draws": 0, "games_played": 0, "win_streak": 0, "best_streak": 0}
                    players_data[uid]["xp"] = players_data[uid].get("xp", 0) + 10
                    save_players(players_data)
                else:
                    room["scores"][other_player] = room["scores"].get(other_player, 0) + 1
                    res_msg = "❌ خطأ! " + other_name + " +1 (الخصم يكسب)"
                    uid = str(other_player)
                    if uid not in players_data:
                        players_data[uid] = {"name": other_name, "xp": 0, "wins": 0, "losses": 0, "draws": 0, "games_played": 0, "win_streak": 0, "best_streak": 0}
                    players_data[uid]["xp"] = players_data[uid].get("xp", 0) + 5
                    save_players(players_data)
                sc = room["scores"]
                p1, p2 = room["players"]
                tournament_winner = check_tournament_winner(room)
                if tournament_winner:
                    extra_notice = record_tournament_result(room, tournament_winner)
                markup = types.InlineKeyboardMarkup()
                markup.add(types.InlineKeyboardButton("🔄 ألعاب من جديد", callback_data="reset_" + code))
                if room.get("tournament_ended"):
                    markup.add(types.InlineKeyboardButton("📤 شارك النتيجة", callback_data="share_" + code))
                for p in room["players"]:
                    my_name = room["names"].get(p, "لاعب")
                    other = room["players"][1] if p == room["players"][0] else room["players"][0]
                    other_name = room["names"].get(other, "خصم")
                    text = ("🏁 " + res_msg + "\n\n"
                           "❓ " + room['quiz']['question'] + "\n"
                           "📝 إجابة " + current_name + ": " + user_answer + "\n"
                           + correct_display + "\n\n"
                           "📊 النتيجة:\n"
                           "🔴 " + my_name + ": " + str(sc.get(p, 0)) + "/10\n"
                           "🔵 " + other_name + ": " + str(sc.get(other, 0)) + "/10")
                    if tournament_winner:
                        room["tournament_ended"] = True
                        text += build_winner_box(room, tournament_winner, extra_notice)
                    if p in room.get("result_msg_ids", {}):
                        try: bot.delete_message(p, room["result_msg_ids"][p])
                        except: pass
                    res_msg_sent = bot.send_message(p, text, parse_mode="HTML", reply_markup=markup)
                    room["result_msg_ids"][p] = res_msg_sent.message_id
                return

    # لو الرسالة مش إجابة على سؤال في دور اللاعب، ابعتها كرسالة شات لخصمه (لو متطابقين)
    relay_chat_message(user_id, message.text, message.message_id)

def handle_speed_answer(room, code, user_id, text):
    correct_answer = room["quiz"]["answer"]
    user_answer = text.strip()
    is_correct = user_answer.lower() == str(correct_answer).strip().lower()
    if not is_correct:
        bot.send_message(user_id, "❌ غلط! جرب تاني بسرعة ⏱️")
        return
    if room["quiz"].get("phase") != "playing":
        return
    room["quiz"]["phase"] = "resolved"
    winner_id = user_id
    loser_id = room["players"][1] if winner_id == room["players"][0] else room["players"][0]
    room["scores"][winner_id] = room["scores"].get(winner_id, 0) + 1
    winner_name = room["names"].get(winner_id, "لاعب")
    uid = str(winner_id)
    if uid not in players_data:
        players_data[uid] = {"name": winner_name, "xp": 0, "wins": 0, "losses": 0, "draws": 0, "games_played": 0, "win_streak": 0, "best_streak": 0}
    players_data[uid]["xp"] = players_data[uid].get("xp", 0) + 10
    save_players(players_data)
    sc = room["scores"]
    tournament_winner = check_tournament_winner(room)
    if tournament_winner:
        extra_notice = record_tournament_result(room, tournament_winner)
    markup = types.InlineKeyboardMarkup()
    markup.add(types.InlineKeyboardButton("🔄 ألعاب من جديد", callback_data="reset_" + code))
    if room.get("tournament_ended"):
        markup.add(types.InlineKeyboardButton("📤 شارك النتيجة", callback_data="share_" + code))
    for p in room["players"]:
        my_name = room["names"].get(p, "لاعب")
        other = room["players"][1] if p == room["players"][0] else room["players"][0]
        other_name = room["names"].get(other, "خصم")
        text_msg = ("🏁 ⚡ " + winner_name + " كان الأسرع! +1\n\n"
                    "❓ " + room['quiz']['question'] + "\n"
                    "✅ " + str(correct_answer) + "\n\n"
                    "📊 النتيجة:\n"
                    "🔴 " + my_name + ": " + str(sc.get(p, 0)) + "/10\n"
                    "🔵 " + other_name + ": " + str(sc.get(other, 0)) + "/10")
        if tournament_winner:
            room["tournament_ended"] = True
            text_msg += build_winner_box(room, tournament_winner, extra_notice)
        if p in room.get("result_msg_ids", {}):
            try: bot.delete_message(p, room["result_msg_ids"][p])
            except: pass
        res_msg_sent = bot.send_message(p, text_msg, parse_mode="HTML", reply_markup=markup)
        room["result_msg_ids"][p] = res_msg_sent.message_id

@bot.callback_query_handler(func=lambda call: call.data.startswith("tf_"))
def handle_tf_answer(call):
    parts = call.data.split("_")
    if len(parts) < 3:
        bot.answer_callback_query(call.id, "❌ بيانات غير صحيحة!")
        return
    code = parts[1]
    answer = parts[2]
    room = game_rooms.get(code)
    if not room or room["type"] != "tf":
        bot.answer_callback_query(call.id, "❌ الغرفة غير موجودة!")
        return
    if room.get("tournament_ended", False):
        bot.answer_callback_query(call.id, "🏆 انتهت البطولة! اضغط 'ألعاب من جديد'.")
        return
    current_player = room["quiz"].get("current_player")
    if current_player is None:
        bot.answer_callback_query(call.id, "⚠️ اللعبة لم تبدأ بعد!")
        return
    if call.message.chat.id != current_player:
        bot.answer_callback_query(call.id, "⚠️ مش دورك!")
        return
    if room["quiz"].get("phase") != "playing":
        bot.answer_callback_query(call.id, "⚠️ ليس الوقت المناسب!")
        return
    if call.message.chat.id in room["quiz"].get("answered", {}):
        bot.answer_callback_query(call.id, "⚠️ أجبت بالفعل!")
        return
    room["quiz"]["answered"][call.message.chat.id] = True
    user_answer = (answer == "true")
    correct_answer = room["quiz"]["answer"]
    is_correct = (user_answer == correct_answer)
    other_player = room["players"][1] if current_player == room["players"][0] else room["players"][0]
    current_name = room["names"].get(current_player, "اللاعب الحالي")
    other_name = room["names"].get(other_player, "اللاعب التاني")
    if is_correct:
        room["scores"][current_player] = room["scores"].get(current_player, 0) + 1
        res_msg = "✅ صح! " + current_name + " +1"
        uid = str(current_player)
        if uid not in players_data:
            players_data[uid] = {"name": current_name, "xp": 0, "wins": 0, "losses": 0, "draws": 0, "games_played": 0, "win_streak": 0, "best_streak": 0}
        players_data[uid]["xp"] = players_data[uid].get("xp", 0) + 10
        save_players(players_data)
    else:
        room["scores"][other_player] = room["scores"].get(other_player, 0) + 1
        res_msg = "❌ خطأ! " + other_name + " +1 (الخصم يكسب)"
        uid = str(other_player)
        if uid not in players_data:
            players_data[uid] = {"name": other_name, "xp": 0, "wins": 0, "losses": 0, "draws": 0, "games_played": 0, "win_streak": 0, "best_streak": 0}
        players_data[uid]["xp"] = players_data[uid].get("xp", 0) + 5
        save_players(players_data)
    sc = room["scores"]
    p1, p2 = room["players"]
    tournament_winner = check_tournament_winner(room)
    if tournament_winner:
        extra_notice = record_tournament_result(room, tournament_winner)
    markup = types.InlineKeyboardMarkup()
    markup.add(types.InlineKeyboardButton("🔄 ألعاب من جديد", callback_data="reset_" + code))
    if room.get("tournament_ended"):
        markup.add(types.InlineKeyboardButton("📤 شارك النتيجة", callback_data="share_" + code))
    for p in room["players"]:
        my_name = room["names"].get(p, "لاعب")
        other = room["players"][1] if p == room["players"][0] else room["players"][0]
        other_name = room["names"].get(other, "خصم")
        user_ans_text = "✅ صح" if user_answer else "❌ خطأ"
        correct_text = "صح" if correct_answer else "خطأ"
        text = ("🏁 " + res_msg + "\n\n"
               "❓ " + room['quiz']['question'] + "\n"
               "📝 إجابة " + current_name + ": " + user_ans_text + "\n"
               "✅ " + correct_text + "\n\n"
               "📊 النتيجة:\n"
               "🔴 " + my_name + ": " + str(sc.get(p, 0)) + "/10\n"
               "🔵 " + other_name + ": " + str(sc.get(other, 0)) + "/10")
        if tournament_winner:
            room["tournament_ended"] = True
            text += build_winner_box(room, tournament_winner, extra_notice)
        if p in room.get("result_msg_ids", {}):
            try: bot.delete_message(p, room["result_msg_ids"][p])
            except: pass
        res_msg_sent = bot.send_message(p, text, parse_mode="HTML", reply_markup=markup)
        room["result_msg_ids"][p] = res_msg_sent.message_id
    bot.answer_callback_query(call.id, "✅ تم!")

@bot.callback_query_handler(func=lambda call: call.data.startswith("reset_"))
def reset_game(call):
    code = call.data.split("_")[1]
    room = game_rooms.get(code)
    if not room:
        bot.answer_callback_query(call.id, "❌ الغرفة غير موجودة!")
        return
    for p_id in room["players"]:
        for key in ["msg_ids", "result_msg_ids", "quiz_msg_ids", "waiting_msg_ids"]:
            if p_id in room.get(key, {}):
                try: bot.delete_message(p_id, room[key][p_id])
                except: pass
    for key in ["msg_ids", "result_msg_ids", "quiz_msg_ids", "waiting_msg_ids"]:
        room[key] = {}
    was_tournament_ended = room.get("tournament_ended", False)
    if was_tournament_ended:
        for p in room["players"]:
            room["scores"][p] = 0
        room["bet_settled"] = False
        room["bet_pot_won"] = 0
    room["tournament_ended"] = False
    old_player = room["quiz"].get("current_player")
    new_player = room["players"][1] if old_player == room["players"][0] else room["players"][0]
    room["quiz"]["current_player"] = new_player
    room["quiz"]["round"] = room["quiz"].get("round", 0) + 1
    room["quiz"]["answered"] = {}
    room["quiz"]["answers"] = {}
    room["quiz"]["phase"] = "playing"
    g_type = room["type"]
    if g_type == "quiz": send_quiz_round(room, code)
    elif g_type == "tf": send_tf_round(room, code)
    elif g_type == "num": send_num_round(room, code)
    elif g_type == "memory": send_memory_round(room, code)
    elif g_type == "chain": send_chain_round(room, code)
    elif g_type == "speed": send_speed_round(room, code)
    bot.answer_callback_query(call.id, "✅ تم إعادة البدء!")

@bot.callback_query_handler(func=lambda call: call.data.startswith("xo_"))
def handle_xo_click(call):
    if is_flooding(call.message.chat.id, 0.3):
        bot.answer_callback_query(call.id, "⏳ بشويش شوية!")
        return
    _, code, pos = call.data.split("_")
    pos = int(pos)
    room = game_rooms.get(code)
    if not room:
        bot.answer_callback_query(call.id, "⚠️ الغرفة غير موجودة!")
        return
    if room.get("tournament_ended", False):
        bot.answer_callback_query(call.id, "🏆 انتهت البطولة! اضغط 'ألعاب من جديد'.")
        return
    if room["turn"] != call.message.chat.id:
        bot.answer_callback_query(call.id, "⚠️ ليس دورك!")
        return
    if room["board"][pos] != " ":
        bot.answer_callback_query(call.id, "⚠️ المربع مش فاضي!")
        return
    player_symbol = "X" if call.message.chat.id == room["players"][0] else "O"
    room["board"][pos] = player_symbol
    room["turn"] = room["players"][1] if room["turn"] == room["players"][0] else room["players"][0]
    for p in room["players"]:
        try:
            bot.edit_message_reply_markup(p, room["msg_ids"][p], reply_markup=get_xo_keyboard(room["board"], code))
        except: pass
    bot.answer_callback_query(call.id, "✅ حطيت " + player_symbol + "!")
    winner = check_winner(room["board"])
    if winner:
        sc = room["scores"]
        p1, p2 = room["players"]
        if winner == "tie":
            for p in room["players"]:
                uid = str(p)
                if uid not in players_data:
                    players_data[uid] = {"name": room["names"].get(p, "لاعب"), "xp": 0, "wins": 0, "losses": 0, "draws": 0, "games_played": 0, "win_streak": 0, "best_streak": 0}
                players_data[uid]["draws"] = players_data[uid].get("draws", 0) + 1
                players_data[uid]["games_played"] = players_data[uid].get("games_played", 0) + 1
            save_players(players_data)
            markup = types.InlineKeyboardMarkup()
            markup.add(types.InlineKeyboardButton("🔄 ألعاب من جديد", callback_data="resetxo_" + code))
            if room.get("tournament_ended"):
                markup.add(types.InlineKeyboardButton("📤 شارك النتيجة", callback_data="share_" + code))
            for p in room["players"]:
                other = p1 if p == p2 else p2
                text = ("🤝 <b>تعادل!</b>\n\n"
                       "📊 النتيجة:\n"
                       "🔴 " + room['names'].get(p, 'اللاعب 1') + ": " + str(sc.get(p, 0)) + "/10\n"
                       "🔵 " + room['names'].get(other, 'اللاعب 2') + ": " + str(sc.get(other, 0)) + "/10")
                if p in room.get("result_msg_ids", {}):
                    try: bot.delete_message(p, room["result_msg_ids"][p])
                    except: pass
                res_msg = bot.send_message(p, text, parse_mode="HTML", reply_markup=markup)
                room["result_msg_ids"][p] = res_msg.message_id
        else:
            win_line = get_win_line(room["board"])
            for p in room["players"]:
                try:
                    bot.edit_message_reply_markup(p, room["msg_ids"][p], reply_markup=get_xo_keyboard(room["board"], code, win_line))
                except: pass
            winner_id = room["players"][0] if winner == "X" else room["players"][1]
            room["scores"][winner_id] = room["scores"].get(winner_id, 0) + 1
            msg = "🏆 فاز " + ("الأول" if winner == "X" else "الثاني") + "! (✅ الخط الفائز موضح فوق)"
            tournament_winner = check_tournament_winner(room)
            if tournament_winner:
                extra_notice = record_tournament_result(room, tournament_winner)
            markup = types.InlineKeyboardMarkup()
            markup.add(types.InlineKeyboardButton("🔄 ألعاب من جديد", callback_data="resetxo_" + code))
            if room.get("tournament_ended"):
                markup.add(types.InlineKeyboardButton("📤 شارك النتيجة", callback_data="share_" + code))
            for p in room["players"]:
                if p in room.get("result_msg_ids", {}):
                    try: bot.delete_message(p, room["result_msg_ids"][p])
                    except: pass
                text = (msg + "\n\n"
                       "📊 النتيجة:\n"
                       "🔴 " + room['names'].get(p1, 'اللاعب 1') + ": " + str(sc.get(p1, 0)) + "/10\n"
                       "🔵 " + room['names'].get(p2, 'اللاعب 2') + ": " + str(sc.get(p2, 0)) + "/10")
                if tournament_winner:
                    room["tournament_ended"] = True
                    text += build_winner_box(room, tournament_winner, extra_notice)
                res_msg = bot.send_message(p, text, parse_mode="HTML", reply_markup=markup)
                room["result_msg_ids"][p] = res_msg.message_id

@bot.callback_query_handler(func=lambda call: call.data.startswith("resetxo_"))
def reset_xo(call):
    code = call.data.split("_")[1]
    room = game_rooms.get(code)
    if not room:
        bot.answer_callback_query(call.id, "❌ الغرفة غير موجودة!")
        return
    for p in room["players"]:
        if p in room.get("result_msg_ids", {}):
            try: bot.delete_message(p, room["result_msg_ids"][p])
            except: pass
        if p in room.get("msg_ids", {}):
            try: bot.delete_message(p, room["msg_ids"][p])
            except: pass
    room["result_msg_ids"] = {}
    room["board"] = [" "] * 9
    room["turn"] = room["players"][0]
    was_tournament_ended = room.get("tournament_ended", False)
    if was_tournament_ended:
        for p in room["players"]:
            room["scores"][p] = 0
        room["bet_settled"] = False
        room["bet_pot_won"] = 0
    room["tournament_ended"] = False
    for p in room["players"]:
        m = bot.send_message(p, "🔄 جولة جديدة! ابدأ اللعب:", reply_markup=get_xo_keyboard(room["board"], code))
        room["msg_ids"][p] = m.message_id
    bot.answer_callback_query(call.id, "✅ جولة جديدة!")

@bot.callback_query_handler(func=lambda call: call.data.startswith("rps_"))
def handle_rps(call):
    if is_flooding(call.message.chat.id):
        bot.answer_callback_query(call.id, "⏳ بشويش شوية!")
        return
    _, code, move = call.data.split("_")
    room = game_rooms.get(code)
    if not room:
        bot.answer_callback_query(call.id, "❌ الغرفة غير موجودة!")
        return
    if room.get("tournament_ended", False):
        bot.answer_callback_query(call.id, "🏆 انتهت البطولة! اضغط 'ألعاب من جديد'.")
        return
    if call.message.chat.id not in room["players"]:
        bot.answer_callback_query(call.id, "⚠️ أنت مش في هذه الغرفة!")
        return
    room["moves"][call.message.chat.id] = move
    bot.answer_callback_query(call.id, "✅ تم تسجيل حركتك!")
    if len(room["moves"]) == 2:
        players = room["players"]
        m1, m2 = room["moves"][players[0]], room["moves"][players[1]]
        moves_map = {"rock": "حجر 🪨", "paper": "ورقة 📄", "scissors": "مقص ✂️"}
        if (m1 == "rock" and m2 == "scissors") or (m1 == "paper" and m2 == "rock") or (m1 == "scissors" and m2 == "paper"):
            room["scores"][players[0]] = room["scores"].get(players[0], 0) + 1
            res = "🎉 فاز " + room['names'].get(players[0], 'اللاعب الأول') + "!"
        elif (m2 == "rock" and m1 == "scissors") or (m2 == "paper" and m1 == "rock") or (m2 == "scissors" and m1 == "paper"):
            room["scores"][players[1]] = room["scores"].get(players[1], 0) + 1
            res = "🎉 فاز " + room['names'].get(players[1], 'اللاعب الثاني') + "!"
        else:
            res = "🤝 تعادل!"
        sc = room["scores"]
        tournament_winner = check_tournament_winner(room)
        if tournament_winner:
            extra_notice = record_tournament_result(room, tournament_winner)
        markup = types.InlineKeyboardMarkup()
        markup.add(types.InlineKeyboardButton("🔄 ألعاب من جديد", callback_data="resetrps_" + code))
        if room.get("tournament_ended"):
            markup.add(types.InlineKeyboardButton("📤 شارك النتيجة", callback_data="share_" + code))
        for p in players:
            if p in room.get("result_msg_ids", {}):
                try: bot.delete_message(p, room["result_msg_ids"][p])
                except: pass
            opponent = players[1] if p == players[0] else players[0]
            text = ("🏁 " + res + "\n\n"
                   "👤 أنت: " + moves_map[room['moves'][p]] + "\n"
                   "🤖 الخصم: " + moves_map[room['moves'][opponent]] + "\n\n"
                   "📊 النتيجة:\n"
                   "🔴 " + room['names'].get(p, 'أنت') + ": " + str(sc.get(p, 0)) + "/10\n"
                   "🔵 " + room['names'].get(opponent, 'خصمك') + ": " + str(sc.get(opponent, 0)) + "/10")
            if tournament_winner:
                room["tournament_ended"] = True
                text += build_winner_box(room, tournament_winner, extra_notice)
            res_msg = bot.send_message(p, text, parse_mode="HTML", reply_markup=markup)
            room["result_msg_ids"][p] = res_msg.message_id
        room["moves"] = {}

@bot.callback_query_handler(func=lambda call: call.data.startswith("resetrps_"))
def reset_rps(call):
    code = call.data.split("_")[1]
    room = game_rooms.get(code)
    if not room:
        bot.answer_callback_query(call.id, "❌ الغرفة غير موجودة!")
        return
    for p in room["players"]:
        if p in room.get("result_msg_ids", {}):
            try: bot.delete_message(p, room["result_msg_ids"][p])
            except: pass
        if p in room.get("msg_ids", {}):
            try: bot.delete_message(p, room["msg_ids"][p])
            except: pass
    room["result_msg_ids"] = {}
    room["msg_ids"] = {}
    room["moves"] = {}
    was_tournament_ended = room.get("tournament_ended", False)
    if was_tournament_ended:
        for p in room["players"]:
            room["scores"][p] = 0
        room["bet_settled"] = False
        room["bet_pot_won"] = 0
    room["tournament_ended"] = False
    for p in room["players"]:
        markup = types.InlineKeyboardMarkup(row_width=3)
        markup.add(
            types.InlineKeyboardButton("🪨", callback_data="rps_" + code + "_rock"),
            types.InlineKeyboardButton("📄", callback_data="rps_" + code + "_paper"),
            types.InlineKeyboardButton("✂️", callback_data="rps_" + code + "_scissors"))
        m = bot.send_message(p, "🔄 جولة جديدة! اختار حركتك 🎮\n📊 النتيجة من 10", reply_markup=markup)
        room["msg_ids"][p] = m.message_id
    bot.answer_callback_query(call.id, "✅ تم إعادة البدء!")

def card_label(value):
    names = {1: "A", 11: "J", 12: "Q", 13: "K"}
    return names.get(value, str(value))

@bot.callback_query_handler(func=lambda call: call.data.startswith("dice_"))
def handle_dice(call):
    if is_flooding(call.message.chat.id):
        bot.answer_callback_query(call.id, "⏳ بشويش شوية!")
        return
    parts = call.data.split("_")
    code = parts[1]
    room = game_rooms.get(code)
    if not room:
        bot.answer_callback_query(call.id, "❌ الغرفة غير موجودة!")
        return
    if room.get("tournament_ended", False):
        bot.answer_callback_query(call.id, "🏆 انتهت البطولة! اضغط 'ألعاب من جديد'.")
        return
    if call.message.chat.id not in room["players"]:
        bot.answer_callback_query(call.id, "⚠️ أنت مش في هذه الغرفة!")
        return
    if call.message.chat.id in room["moves"]:
        bot.answer_callback_query(call.id, "⏳ انتظر خصمك!")
        return
    roll = random.randint(1, 6)
    room["moves"][call.message.chat.id] = roll
    bot.answer_callback_query(call.id, "🎲 رميت: " + str(roll))
    if len(room["moves"]) == 2:
        players = room["players"]
        v1, v2 = room["moves"][players[0]], room["moves"][players[1]]
        if v1 > v2:
            room["scores"][players[0]] = room["scores"].get(players[0], 0) + 1
            res = "🎉 فاز " + room['names'].get(players[0], 'اللاعب الأول') + "!"
        elif v2 > v1:
            room["scores"][players[1]] = room["scores"].get(players[1], 0) + 1
            res = "🎉 فاز " + room['names'].get(players[1], 'اللاعب الثاني') + "!"
        else:
            res = "🤝 تعادل!"
        sc = room["scores"]
        tournament_winner = check_tournament_winner(room)
        if tournament_winner:
            extra_notice = record_tournament_result(room, tournament_winner)
        markup = types.InlineKeyboardMarkup()
        markup.add(types.InlineKeyboardButton("🔄 ألعاب من جديد", callback_data="resetdice_" + code))
        if room.get("tournament_ended"):
            markup.add(types.InlineKeyboardButton("📤 شارك النتيجة", callback_data="share_" + code))
        for p in players:
            if p in room.get("result_msg_ids", {}):
                try: bot.delete_message(p, room["result_msg_ids"][p])
                except: pass
            opponent = players[1] if p == players[0] else players[0]
            text = ("🏁 " + res + "\n\n"
                   "🎲 أنت: " + str(room['moves'][p]) + "\n"
                   "🎲 الخصم: " + str(room['moves'][opponent]) + "\n\n"
                   "📊 النتيجة:\n"
                   "🔴 " + room['names'].get(p, 'أنت') + ": " + str(sc.get(p, 0)) + "/10\n"
                   "🔵 " + room['names'].get(opponent, 'خصمك') + ": " + str(sc.get(opponent, 0)) + "/10")
            if tournament_winner:
                room["tournament_ended"] = True
                text += build_winner_box(room, tournament_winner, extra_notice)
            res_msg = bot.send_message(p, text, parse_mode="HTML", reply_markup=markup)
            room["result_msg_ids"][p] = res_msg.message_id
        room["moves"] = {}

@bot.callback_query_handler(func=lambda call: call.data.startswith("resetdice_"))
def reset_dice(call):
    code = call.data.split("_")[1]
    room = game_rooms.get(code)
    if not room:
        bot.answer_callback_query(call.id, "❌ الغرفة غير موجودة!")
        return
    for p in room["players"]:
        if p in room.get("result_msg_ids", {}):
            try: bot.delete_message(p, room["result_msg_ids"][p])
            except: pass
        if p in room.get("msg_ids", {}):
            try: bot.delete_message(p, room["msg_ids"][p])
            except: pass
    room["result_msg_ids"] = {}
    room["msg_ids"] = {}
    room["moves"] = {}
    was_tournament_ended = room.get("tournament_ended", False)
    if was_tournament_ended:
        for p in room["players"]:
            room["scores"][p] = 0
        room["bet_settled"] = False
        room["bet_pot_won"] = 0
    room["tournament_ended"] = False
    for p in room["players"]:
        markup = types.InlineKeyboardMarkup()
        markup.add(types.InlineKeyboardButton("🎲 ارمي النرد", callback_data="dice_" + code + "_roll"))
        m = bot.send_message(p, "🔄 جولة جديدة! اضغط عشان ترمي النرد:", reply_markup=markup)
        room["msg_ids"][p] = m.message_id
    bot.answer_callback_query(call.id, "✅ تم إعادة البدء!")

@bot.callback_query_handler(func=lambda call: call.data.startswith("cards_"))
def handle_cards(call):
    if is_flooding(call.message.chat.id):
        bot.answer_callback_query(call.id, "⏳ بشويش شوية!")
        return
    parts = call.data.split("_")
    code = parts[1]
    room = game_rooms.get(code)
    if not room:
        bot.answer_callback_query(call.id, "❌ الغرفة غير موجودة!")
        return
    if room.get("tournament_ended", False):
        bot.answer_callback_query(call.id, "🏆 انتهت البطولة! اضغط 'ألعاب من جديد'.")
        return
    if call.message.chat.id not in room["players"]:
        bot.answer_callback_query(call.id, "⚠️ أنت مش في هذه الغرفة!")
        return
    if call.message.chat.id in room["moves"]:
        bot.answer_callback_query(call.id, "⏳ انتظر خصمك!")
        return
    card = random.randint(1, 13)
    room["moves"][call.message.chat.id] = card
    bot.answer_callback_query(call.id, "🃏 ورقتك: " + card_label(card))
    if len(room["moves"]) == 2:
        players = room["players"]
        v1, v2 = room["moves"][players[0]], room["moves"][players[1]]
        if v1 > v2:
            room["scores"][players[0]] = room["scores"].get(players[0], 0) + 1
            res = "🎉 فاز " + room['names'].get(players[0], 'اللاعب الأول') + "!"
        elif v2 > v1:
            room["scores"][players[1]] = room["scores"].get(players[1], 0) + 1
            res = "🎉 فاز " + room['names'].get(players[1], 'اللاعب الثاني') + "!"
        else:
            res = "🤝 تعادل!"
        sc = room["scores"]
        tournament_winner = check_tournament_winner(room)
        if tournament_winner:
            extra_notice = record_tournament_result(room, tournament_winner)
        markup = types.InlineKeyboardMarkup()
        markup.add(types.InlineKeyboardButton("🔄 ألعاب من جديد", callback_data="resetcards_" + code))
        if room.get("tournament_ended"):
            markup.add(types.InlineKeyboardButton("📤 شارك النتيجة", callback_data="share_" + code))
        for p in players:
            if p in room.get("result_msg_ids", {}):
                try: bot.delete_message(p, room["result_msg_ids"][p])
                except: pass
            opponent = players[1] if p == players[0] else players[0]
            text = ("🏁 " + res + "\n\n"
                   "🃏 أنت: " + card_label(room['moves'][p]) + "\n"
                   "🃏 الخصم: " + card_label(room['moves'][opponent]) + "\n\n"
                   "📊 النتيجة:\n"
                   "🔴 " + room['names'].get(p, 'أنت') + ": " + str(sc.get(p, 0)) + "/10\n"
                   "🔵 " + room['names'].get(opponent, 'خصمك') + ": " + str(sc.get(opponent, 0)) + "/10")
            if tournament_winner:
                room["tournament_ended"] = True
                text += build_winner_box(room, tournament_winner, extra_notice)
            res_msg = bot.send_message(p, text, parse_mode="HTML", reply_markup=markup)
            room["result_msg_ids"][p] = res_msg.message_id
        room["moves"] = {}

@bot.callback_query_handler(func=lambda call: call.data.startswith("resetcards_"))
def reset_cards(call):
    code = call.data.split("_")[1]
    room = game_rooms.get(code)
    if not room:
        bot.answer_callback_query(call.id, "❌ الغرفة غير موجودة!")
        return
    for p in room["players"]:
        if p in room.get("result_msg_ids", {}):
            try: bot.delete_message(p, room["result_msg_ids"][p])
            except: pass
        if p in room.get("msg_ids", {}):
            try: bot.delete_message(p, room["msg_ids"][p])
            except: pass
    room["result_msg_ids"] = {}
    room["msg_ids"] = {}
    room["moves"] = {}
    was_tournament_ended = room.get("tournament_ended", False)
    if was_tournament_ended:
        for p in room["players"]:
            room["scores"][p] = 0
        room["bet_settled"] = False
        room["bet_pot_won"] = 0
    room["tournament_ended"] = False
    for p in room["players"]:
        markup = types.InlineKeyboardMarkup()
        markup.add(types.InlineKeyboardButton("🃏 اسحب ورقة", callback_data="cards_" + code + "_draw"))
        m = bot.send_message(p, "🔄 جولة جديدة! اضغط عشان تسحب ورقة:", reply_markup=markup)
        room["msg_ids"][p] = m.message_id
    bot.answer_callback_query(call.id, "✅ تم إعادة البدء!")


@bot.callback_query_handler(func=lambda call: call.data.startswith("share_"))
def share_result(call):
    code = call.data.split("_")[1]
    room = game_rooms.get(code)
    if not room:
        bot.answer_callback_query(call.id, "❌ الغرفة انتهت بالفعل!")
        return
    players = room["players"]
    sc = room["scores"]
    names = room["names"]
    text = ("🎮 نتيجة مباراة " + room.get("type", "").upper() + " في بوت الألعاب!\n\n" +
            names.get(players[0], "لاعب 1") + ": " + str(sc.get(players[0], 0)) + "/10\n" +
            names.get(players[1], "لاعب 2") + ": " + str(sc.get(players[1], 0)) + "/10\n\n" +
            "🚀 تعالى العب معايا!")
    bot.answer_callback_query(call.id, "✅ اتبعتلك رسالة تقدر تنسخها وتشاركها")
    bot.send_message(call.message.chat.id, text)

# ==================== لوحة تحكم الأدمن ====================
@bot.message_handler(func=lambda m: m.text == '🛠️ لوحة الأدمن')
@bot.message_handler(commands=['admin'])
def admin_dashboard(message):
    if message.chat.id not in ADMIN_IDS:
        return
    real_players = {k: v for k, v in players_data.items() if k != "_state"}
    total = len(real_players)
    today = datetime.now().strftime("%Y-%m-%d")
    active_today = sum(1 for d in real_players.values() if (d.get("last_active") or "").startswith(today))
    top = sorted(real_players.items(), key=lambda x: x[1]["xp"], reverse=True)[:3]
    total_games = sum(d.get("games_played", 0) for d in real_players.values())
    text = ("🛠️ <b>لوحة تحكم الأدمن</b>\n" + ("─" * 24) +
            "\n👥 إجمالي اللاعبين: <b>" + str(total) + "</b>" +
            "\n🟢 نشطين اليوم: <b>" + str(active_today) + "</b>" +
            "\n🎮 إجمالي المباريات: <b>" + str(total_games) + "</b>" +
            "\n🏠 غرف نشطة الآن: <b>" + str(len(game_rooms)) + "</b>\n\n🥇 أعلى 3 لاعبين:\n")
    for i, (uid, d) in enumerate(top, 1):
        text += str(i) + ". " + display_name(d) + " — " + str(d["xp"]) + " XP\n"
    text += "\n📢 للبث لجميع اللاعبين اكتب: /broadcast ثم رسالتك"
    bot.send_message(message.chat.id, text, parse_mode="HTML")

@bot.message_handler(commands=['broadcast'])
def broadcast_cmd(message):
    if message.chat.id not in ADMIN_IDS:
        return
    msg = bot.send_message(message.chat.id, "✍️ ابعت الرسالة اللي عايز تبثها لكل اللاعبين:")
    bot.register_next_step_handler(msg, do_broadcast)

def do_broadcast(message):
    if message.chat.id not in ADMIN_IDS:
        return
    text = message.text
    sent, failed = 0, 0
    for uid in list(players_data.keys()):
        if uid == "_state": continue
        try:
            bot.send_message(int(uid), "📢 <b>إعلان من الإدارة</b>\n\n" + text, parse_mode="HTML")
            sent += 1
        except:
            failed += 1
    bot.send_message(message.chat.id, "✅ اتبعتت الرسالة لـ " + str(sent) + " لاعب (فشلت مع " + str(failed) + ")")

# ==================== تحديث تلقائي أسبوعي + نسخ احتياطي ====================
def get_current_week_key():
    y, w, _ = datetime.now().isocalendar()
    return str(y) + "-W" + str(w)

def weekly_reset_check():
    state = players_data.setdefault("_state", {"week": None, "bot_username": None})
    current_week = get_current_week_key()
    if state.get("week") is None:
        state["week"] = current_week
        save_players(players_data)
        return
    if state["week"] != current_week:
        real_players = {k: v for k, v in players_data.items() if k != "_state"}
        ranked = sorted(real_players.items(), key=lambda x: x[1].get("weekly_xp", 0), reverse=True)
        winner = ranked[0] if ranked and ranked[0][1].get("weekly_xp", 0) > 0 else None
        if winner:
            wuid, wdata = winner
            wdata["xp"] = wdata.get("xp", 0) + 100
            try:
                bot.send_message(int(wuid), "🏆🎉 مبروك! أنت بطل ترتيب الأسبوع الماضي بـ " +
                                  str(wdata.get('weekly_xp', 0)) + " XP وكسبت مكافأة <b>100 XP</b> إضافية!",
                                  parse_mode="HTML")
            except: pass
        for d in real_players.values():
            d["weekly_xp"] = 0
        state["week"] = current_week
        save_players(players_data)

def backup_players_file():
    try:
        if os.path.exists(PLAYERS_FILE):
            backup_name = "players_data_backup_" + datetime.now().strftime("%Y%m%d") + ".json"
            with open(PLAYERS_FILE, "r", encoding="utf-8") as src, open(backup_name, "w", encoding="utf-8") as dst:
                dst.write(src.read())
    except Exception as e:
        print("⚠️ فشل النسخ الاحتياطي:", e)

def background_maintenance_loop():
    import time
    while True:
        try:
            weekly_reset_check()
            backup_players_file()
        except Exception as e:
            print("⚠️ خطأ في المهمة الدورية:", e)
        time.sleep(3600)  # كل ساعة

threading.Thread(target=background_maintenance_loop, daemon=True).start()


bot.infinity_polling()
