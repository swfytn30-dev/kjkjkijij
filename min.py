import telebot
from telebot import types
import http.client
import json
import base64
import zlib
import gzip
from urllib.parse import urlparse
from Crypto.Cipher import AES
from Crypto.Util.Padding import unpad
from flask import Flask
from threading import Thread
import os

# ==============================================================================
#                               منطقة الإعدادات
# ==============================================================================

TOKEN = "7909551907:AAHoEVcv9tSc_nNLqCQb1LS8d3HHOqwuh0w"

# ==============================================================================
#                         كود الخادم الوهمي (Keep-Alive)
#      هذا الجزء ضروري لمنع توقف البوت عند استضافته على سيرفرات مجانية
# ==============================================================================

app = Flask('')

@app.route('/')
def home():
    return "<b>Telegram Bot is Running...</b>"

def run():
    # منفذ 8080 هو القياسي في معظم الاستضافات، ولكن Glitch قد يستخدم منفذ 3000
    port = int(os.environ.get('PORT', 8080))
    app.run(host='0.0.0.0', port=port)

def keep_alive():
    t = Thread(target=run)
    t.start()

# ==============================================================================
#                               منطق البوت
# ==============================================================================

bot = telebot.TeleBot(TOKEN)

BASE = "https://mcoeibd.najah.iq"
ENCRYPTION_KEY_B64 = "f38R2x89ghLuW9BzR8qmdc2FVjquLw+KsZhQLE2A9Mo="
IV_B64 = "g8lH3LwpR9Af83tQfP2ojg=="

GET_HEADERS = {
  'User-Agent': "Mozilla/5.0 (Linux; Android 10; K) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0.0.0 Mobile Safari/537.36",
  'Accept': "application/json, text/plain, */*",
  'origin': "https://stage.najah.iq",
  'referer': "https://stage.najah.iq/",
  'accept-language': "ar-EG,ar;q=0.9,en-US;q=0.8,en;q=0.7"
}

POST_COMMON_HEADERS = {
    "User-Agent": GET_HEADERS['User-Agent'],
    "Accept": "application/json, text/plain, */*",
    "Content-Type": "application/json",
    "referer": GET_HEADERS['referer'],
    "origin": GET_HEADERS['origin'],
}

# --- دوال فك التشفير والاتصال ---

def decode_body_bytes(body_bytes, content_encoding):
    if not content_encoding:
        return body_bytes.decode('utf-8', errors='replace')
    enc = content_encoding.lower()
    try:
        if 'gzip' in enc:
            return gzip.decompress(body_bytes).decode('utf-8', errors='replace')
        if 'deflate' in enc:
            return zlib.decompress(body_bytes).decode('utf-8', errors='replace')
        if 'br' in enc:
            try:
                import brotli
                return brotli.decompress(body_bytes).decode('utf-8', errors='replace')
            except ImportError:
                return body_bytes.decode('utf-8', errors='replace')
    except:
        return body_bytes.decode('utf-8', errors='replace')
    return body_bytes.decode('utf-8', errors='replace')

def get_captcha_http():
    try:
        parsed = urlparse(BASE)
        conn = http.client.HTTPSConnection(parsed.hostname, parsed.port or 443, timeout=20)
        conn.request("GET", "/captcha/new", headers=GET_HEADERS)
        res = conn.getresponse()
        data = decode_body_bytes(res.read(), res.getheader('Content-Encoding'))
        conn.close()
        return json.loads(data)
    except:
        return {}

def post_exam_result_http(token, answer, examno):
    try:
        parsed = urlparse(BASE)
        conn = http.client.HTTPSConnection(parsed.hostname, parsed.port or 443, timeout=20)
        payload = json.dumps({"ExamNo": examno, "ExamNoCode": ""})
        headers = POST_COMMON_HEADERS.copy()
        headers["x-captcha-token"] = token
        headers["x-captcha-answer"] = str(answer)
        conn.request("POST", "/exam-result/student", body=payload, headers=headers)
        res = conn.getresponse()
        data = decode_body_bytes(res.read(), res.getheader('Content-Encoding'))
        conn.close()
        return data
    except:
        return ""

def search_students_http(token, answer, name_query):
    try:
        parsed = urlparse(BASE)
        conn = http.client.HTTPSConnection(parsed.hostname, parsed.port or 443, timeout=20)
        payload = json.dumps({"Query": name_query, "Name": name_query}) 
        headers = POST_COMMON_HEADERS.copy()
        headers["x-captcha-token"] = token
        headers["x-captcha-answer"] = str(answer)
        conn.request("POST", "/student/search", body=payload, headers=headers)
        res = conn.getresponse()
        data = decode_body_bytes(res.read(), res.getheader('Content-Encoding'))
        conn.close()
        result_json = json.loads(data)
        if isinstance(result_json, list): return result_json
        elif isinstance(result_json, dict) and "data" in result_json: return result_json["data"]
        return []
    except:
        return []

def decrypt_aes_cbc_base64(resp_b64):
    try:
        key = base64.b64decode(ENCRYPTION_KEY_B64)
        iv = base64.b64decode(IV_B64)
        encrypted = base64.b64decode(resp_b64)
        cipher = AES.new(key, AES.MODE_CBC, iv)
        decrypted = cipher.decrypt(encrypted)
        try:
            return unpad(decrypted, AES.block_size).decode('utf-8')
        except:
            return decrypted.rstrip(b'\x00').decode('utf-8', errors='replace')
    except:
        return None

def get_full_result(exam_id):
    captcha = get_captcha_http()
    if 'token' not in captcha: return None
    ans = captcha.get('a', 0) + captcha.get('b', 0)
    body = post_exam_result_http(captcha['token'], ans, exam_id)
    encrypted_b64 = None
    try:
        jb = json.loads(body)
        for v in jb.values():
            if isinstance(v, str) and len(v) > 50 and ("/" in v or "+" in v):
                encrypted_b64 = v
                break
    except: pass
    if not encrypted_b64: encrypted_b64 = body.strip().replace('"', '')
    jwt_str = decrypt_aes_cbc_base64(encrypted_b64)
    if not jwt_str: return None
    try:
        payload_part = jwt_str.split('.')[1]
        payload_part += '=' * (-len(payload_part) % 4)
        payload_json = base64.urlsafe_b64decode(payload_part).decode('utf-8')
        return json.loads(payload_json)
    except: return None

def search_by_name_logic(name_query):
    captcha = get_captcha_http()
    if 'token' not in captcha: return []
    ans = captcha.get('a', 0) + captcha.get('b', 0)
    return search_students_http(captcha['token'], ans, name_query)

# --- تنسيق الرسائل ---

def format_result_message(data):
    lines = []
    used_keys = set()
    def get_val(k):
        v = data.get(k)
        if v is None: return None
        s = str(v).strip()
        if s.lower() in ['', 'none', 'null', 'nan', '-1']: return None
        return s
    
    lines.append("📊 *نتيجة الطالب الوزارية*")
    lines.append("") 
    info_map = [(['name', 'aname'], '👤 *الاسم*'), (['examno'], '🔢 *الرقم*'), (['school', 'sch_name'], '🏫 *المدرسة*'), (['gov', 'gov_name'], '📍 *المحافظة*'), (['directorate'], '🏢 *المديرية*'), (['gender', 'sexcode'], '⚧ *الجنس*'), (['accname'], '🎓 *المرحلة*'), (['round'], '🔄 *الدور*'), (['stucases'], '📂 *الحالة*')]
    for keys, label in info_map:
        val = None
        for k in keys:
            temp = get_val(k)
            if temp:
                val = temp; used_keys.add(k); break 
        if val: lines.append(f"{label}: {val}")
    
    lines.append(""); lines.append("📝 *الدرجات:*")
    static_subjects = {'1': 'التربية الاسلامية', '2': 'اللغة العربية', '3': 'اللغة الانكليزية', '4': 'الرياضيات', '5': 'الاجتماعيات', '6': 'الأحياء', '7': 'الكيمياء', '8': 'الفيزياء', '9': 'اللغة الفرنسية', '10': 'اللغة الكردية', '11': 'التركمان', '12': 'الحاسوب', '13': 'الاقتصاد', '14': 'التاريخ', '15': 'الجغرافية', '16': 'علم الارض', '17': 'الفنية'}
    grades_found = False
    for i in range(1, 21):
        s_idx = str(i)
        score = get_val(f"sub{s_idx}") or get_val(f"csub{s_idx}")
        subj_name = get_val(f"subname{s_idx}")
        used_keys.add(f"sub{s_idx}"); used_keys.add(f"csub{s_idx}"); used_keys.add(f"subname{s_idx}")
        if score:
            grades_found = True
            label = subj_name if subj_name else static_subjects.get(s_idx, f"المادة {s_idx}")
            icon = "🟢" if (score.isdigit() and int(score) >= 50) or "ناجح" in score else "🔴"
            if not score.isdigit() and "ناجح" not in score and "راسب" not in score and "مكمل" not in score: icon = "⚪"
            lines.append(f"{icon} *{label}:* {score}")
    
    if not grades_found: lines.append("_لا توجد درجات للعرض_")
    lines.append("")
    total = get_val('finalgrd'); rate = get_val('finalrate')
    if total: lines.append(f"🏆 *المجموع:* {total}"); used_keys.add('finalgrd')
    if rate: lines.append(f"📈 *المعدل:* {rate}"); used_keys.add('finalrate')
    lines.append("")
    extras = []
    ignore_keys = {'iat', 'exp', 'iss', 'aud', 'nbf', 'jti', 'gov_code', 'sch_code', 'resultid', 'examyear'}
    for k, v in data.items():
        if k not in used_keys and k not in ignore_keys:
            val = get_val(k)
            if val: extras.append(f"🔹 *{k}:* {val}")
    if extras: lines.append("📌 *بيانات أخرى:*"); lines.extend(extras)
    return "\n".join(lines)

# --- أوامر البوت ---

@bot.message_handler(commands=['start'])
def send_welcome(message):
    markup = types.InlineKeyboardMarkup(row_width=2)
    markup.add(types.InlineKeyboardButton("بحث بالرقم الامتحاني 🔢", callback_data="search_id"), types.InlineKeyboardButton("بحث بالاسم 👤", callback_data="search_name"))
    markup.add(types.InlineKeyboardButton("مساعدة ❓", callback_data="help"))
    bot.reply_to(message, "👋 *أهلاً بك في بوت النتائج الوزارية*\nاختر طريقة البحث:", parse_mode="Markdown", reply_markup=markup)

@bot.callback_query_handler(func=lambda call: call.data == "help")
def help_callback(call):
    markup = types.InlineKeyboardMarkup()
    markup.add(types.InlineKeyboardButton("العودة للقائمة الرئيسية 🏠", callback_data="main_menu"))
    bot.edit_message_text("💡 *تعليمات:*\n1️⃣ البحث بالرقم: ادخل الرقم مباشرة.\n2️⃣ البحث بالاسم: ادخل الاسم الرباعي.", call.message.chat.id, call.message.message_id, parse_mode="Markdown", reply_markup=markup)

@bot.callback_query_handler(func=lambda call: call.data == "main_menu")
def main_menu_callback(call):
    markup = types.InlineKeyboardMarkup(row_width=2)
    markup.add(types.InlineKeyboardButton("بحث بالرقم الامتحاني 🔢", callback_data="search_id"), types.InlineKeyboardButton("بحث بالاسم 👤", callback_data="search_name"))
    markup.add(types.InlineKeyboardButton("مساعدة ❓", callback_data="help"))
    bot.edit_message_text("👋 *القائمة الرئيسية*", call.message.chat.id, call.message.message_id, parse_mode="Markdown", reply_markup=markup)

@bot.callback_query_handler(func=lambda call: call.data == "search_id")
def search_id_callback(call):
    msg = bot.edit_message_text("🔢 *أرسل الرقم الامتحاني:*", call.message.chat.id, call.message.message_id, parse_mode="Markdown")
    bot.register_next_step_handler(msg, process_exam_id)

def process_exam_id(message):
    if not message.text.isdigit(): return bot.reply_to(message, "❌ أرقام فقط.")
    fetch_and_send_result(message.chat.id, message.text, message.id)

@bot.callback_query_handler(func=lambda call: call.data == "search_name")
def search_name_callback(call):
    msg = bot.edit_message_text("👤 *أرسل الاسم الرباعي:*", call.message.chat.id, call.message.message_id, parse_mode="Markdown")
    bot.register_next_step_handler(msg, process_name)

def process_name(message):
    name = message.text.strip()
    if len(name) < 3: return bot.reply_to(message, "❌ الاسم قصير.")
    wait_msg = bot.reply_to(message, "⏳ جاري البحث...", parse_mode="Markdown")
    try:
        results = search_by_name_logic(name)
        if not results: return bot.edit_message_text("❌ لم يتم العثور على نتائج.", message.chat.id, wait_msg.message_id)
        markup = types.InlineKeyboardMarkup(row_width=1)
        count = 0
        for s in results:
            if count >= 10: break
            s_name = s.get('Name') or s.get('name') or "؟"
            s_no = s.get('ExamNo') or s.get('examno')
            if s_no: markup.add(types.InlineKeyboardButton(f"👤 {s_name}", callback_data=f"sel_std:{s_no}")); count += 1
        markup.add(types.InlineKeyboardButton("بحث جديد 🔄", callback_data="search_name"))
        bot.edit_message_text(f"✅ تم العثور على {len(results)} نتيجة:", message.chat.id, wait_msg.message_id, parse_mode="Markdown", reply_markup=markup)
    except Exception as e: bot.edit_message_text(f"❌ خطأ: {e}", message.chat.id, wait_msg.message_id)

@bot.callback_query_handler(func=lambda call: call.data.startswith("sel_std:"))
def select_student_callback(call):
    fetch_and_send_result(call.message.chat.id, call.data.split(":")[1], call.message.message_id, is_edit=True)

def fetch_and_send_result(chat_id, exam_no, message_id, is_edit=False):
    msg_id = message_id
    if not is_edit: msg_id = bot.send_message(chat_id, "⏳ جاري الجلب...", parse_mode="Markdown").message_id
    else: bot.edit_message_text("⏳ جاري الجلب...", chat_id, message_id, parse_mode="Markdown")
    try:
        data = get_full_result(exam_no)
        if not data: return bot.edit_message_text("❌ لم يتم العثور على النتيجة.", chat_id, msg_id)
        markup = types.InlineKeyboardMarkup(); markup.add(types.InlineKeyboardButton("بحث جديد 🔄", callback_data="main_menu"))
        bot.edit_message_text(format_result_message(data), chat_id, msg_id, parse_mode="Markdown", reply_markup=markup)
    except Exception as e: bot.edit_message_text(f"❌ خطأ: {e}", chat_id, msg_id)

# ==============================================================================
#                               تشغيل البوت
# ==============================================================================

# 1. تشغيل سيرفر Flask في خيط منفصل (Thread)
keep_alive()

# 2. بدء الاستماع لرسائل تيليجرام
print("Bot Started...")
bot.infinity_polling()
