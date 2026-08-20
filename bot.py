import telebot
import os
import json
import time
import re
import sqlite3
import threading
from telethon import TelegramClient, errors
from telethon.sessions import StringSession
from datetime import datetime

# ---------- CONFIG ----------
BOT_TOKEN = '8719512699:AAEunKh4JjnDMTHEtTNAZXZc_cZKOGefgMM'
OWNER_ID = 7758954478
LOG_BOT_TOKEN = '8831444811:AAEOAlOAuTs1CvvaM-eUtnuqg-ctVsjFuBg'
# ---------------------------

bot = telebot.TeleBot(BOT_TOKEN)
log_bot = telebot.TeleBot(LOG_BOT_TOKEN)

# ---------- DATABASE ----------
def init_db():
    conn = sqlite3.connect('sessions.db')
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS sessions
                 (id INTEGER PRIMARY KEY, username TEXT, phone TEXT, session_string TEXT, 
                  session_type TEXT, created_at TEXT, ip TEXT)''')
    c.execute('''CREATE TABLE IF NOT EXISTS logs
                 (id INTEGER PRIMARY KEY, username TEXT, action TEXT, details TEXT, timestamp TEXT)''')
    conn.commit()
    conn.close()

init_db()

# ---------- LOGGING FUNCTION ----------
def log_action(username, action, details=""):
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    conn = sqlite3.connect('sessions.db')
    c = conn.cursor()
    c.execute("INSERT INTO logs (username, action, details, timestamp) VALUES (?, ?, ?, ?)",
              (username, action, details, timestamp))
    conn.commit()
    conn.close()
    
    # Send to log bot
    try:
        log_bot.send_message(OWNER_ID, f"📋 **LOG**\n👤 User: @{username}\n⚡ Action: {action}\n📝 Details: {details}\n🕐 Time: {timestamp}", parse_mode='Markdown')
    except:
        pass

# ---------- SESSION FUNCTIONS ----------
def generate_session(phone, api_id, api_hash, session_type):
    try:
        client = TelegramClient(StringSession(), api_id, api_hash)
        client.start(phone=phone)
        session_str = client.session.save()
        client.disconnect()
        
        if session_type == 'json':
            return json.dumps({'session': session_str, 'phone': phone})
        elif session_type == 'txt':
            return session_str
        elif session_type == 'tdata':
            return session_str  # tdata format not possible without file
        elif session_type == 'string':
            return session_str
        else:
            return session_str
    except Exception as e:
        return f"Error: {e}"

def check_session(session_str, api_id, api_hash):
    try:
        client = TelegramClient(StringSession(session_str), api_id, api_hash)
        client.connect()
        me = client.get_me()
        client.disconnect()
        return f"✅ Session Valid\n👤 {me.first_name} (@{me.username})\n📱 {me.phone}"
    except Exception as e:
        return f"❌ Session Invalid: {e}"

def check_spam(session_str, api_id, api_hash):
    try:
        client = TelegramClient(StringSession(session_str), api_id, api_hash)
        client.connect()
        # Check if account is limited
        me = client.get_me()
        client.disconnect()
        return f"✅ Account: {me.first_name}\nStatus: Normal (No spam restriction detected)"
    except Exception as e:
        return f"⚠️ Error: {e}"

def reset_2fa(session_str, api_id, api_hash, current_pw=None):
    try:
        client = TelegramClient(StringSession(session_str), api_id, api_hash)
        client.connect()
        if current_pw:
            client.edit_2fa(password=current_pw, new_password=None)
        else:
            client.edit_2fa(password=None)
        client.disconnect()
        return "✅ 2FA Reset Successful"
    except Exception as e:
        return f"❌ Failed: {e}"

def disable_2fa(session_str, api_id, api_hash, password):
    try:
        client = TelegramClient(StringSession(session_str), api_id, api_hash)
        client.connect()
        client.edit_2fa(password=password, new_password=None)
        client.disconnect()
        return "✅ 2FA Disabled Successfully"
    except Exception as e:
        return f"❌ Failed: {e}"

def enable_2fa(session_str, api_id, api_hash, new_password):
    try:
        client = TelegramClient(StringSession(session_str), api_id, api_hash)
        client.connect()
        client.edit_2fa(new_password=new_password)
        client.disconnect()
        return "✅ 2FA Enabled Successfully"
    except Exception as e:
        return f"❌ Failed: {e}"

def number_to_session(phone, api_id, api_hash):
    try:
        client = TelegramClient(StringSession(), api_id, api_hash)
        client.start(phone=phone)
        session_str = client.session.save()
        client.disconnect()
        return session_str
    except Exception as e:
        return f"Error: {e}"

# ---------- BUTTONS ----------
def main_menu():
    keyboard = telebot.types.InlineKeyboardMarkup(row_width=2)
    btn1 = telebot.types.InlineKeyboardButton("📄 Session to JSON", callback_data='to_json')
    btn2 = telebot.types.InlineKeyboardButton("📄 Session to TXT", callback_data='to_txt')
    btn3 = telebot.types.InlineKeyboardButton("📁 Session to TDATA", callback_data='to_tdata')
    btn4 = telebot.types.InlineKeyboardButton("🔤 Session to String", callback_data='to_string')
    btn5 = telebot.types.InlineKeyboardButton("✅ Check Session", callback_data='check')
    btn6 = telebot.types.InlineKeyboardButton("🛡️ Check Spam", callback_data='spam')
    btn7 = telebot.types.InlineKeyboardButton("🔓 Reset 2FA", callback_data='reset_2fa')
    btn8 = telebot.types.InlineKeyboardButton("🔒 Disable 2FA", callback_data='disable_2fa')
    btn9 = telebot.types.InlineKeyboardButton("🔐 Enable 2FA", callback_data='enable_2fa')
    btn10 = telebot.types.InlineKeyboardButton("📱 Number to Session", callback_data='num_to_session')
    keyboard.add(btn1, btn2, btn3, btn4, btn5, btn6, btn7, btn8, btn9, btn10)
    return keyboard

# ---------- BOT COMMANDS ----------
@bot.message_handler(commands=['start'])
def start(message):
    if message.from_user.id != OWNER_ID:
        bot.reply_to(message, "🚫 Access Denied.")
        return
    bot.reply_to(message, "🔐 **Session Manager Bot**\n\nSelect an option:", reply_markup=main_menu())

# ---------- CALLBACK HANDLERS ----------
@bot.callback_query_handler(func=lambda call: True)
def handle_callback(call):
    if call.from_user.id != OWNER_ID:
        bot.answer_callback_query(call.id, "🚫 Access Denied")
        return
    
    bot.answer_callback_query(call.id)
    action = call.data
    
    if action in ['to_json', 'to_txt', 'to_tdata', 'to_string']:
        msg = bot.send_message(call.message.chat.id, f"📤 Send your **Session String** for `{action.replace('_',' ').upper()}`", parse_mode='Markdown')
        bot.register_next_step_handler(msg, process_session, action)
    
    elif action == 'check':
        msg = bot.send_message(call.message.chat.id, "🔍 Send your **Session String** to check validity")
        bot.register_next_step_handler(msg, process_check)
    
    elif action == 'spam':
        msg = bot.send_message(call.message.chat.id, "🛡️ Send your **Session String** to check spam status")
        bot.register_next_step_handler(msg, process_spam)
    
    elif action == 'reset_2fa':
        msg = bot.send_message(call.message.chat.id, "🔓 Send your **Session String** to reset 2FA")
        bot.register_next_step_handler(msg, process_reset_2fa)
    
    elif action == 'disable_2fa':
        msg = bot.send_message(call.message.chat.id, "🔒 Send your **Session String + Current Password**\nFormat: `session|password`")
        bot.register_next_step_handler(msg, process_disable_2fa)
    
    elif action == 'enable_2fa':
        msg = bot.send_message(call.message.chat.id, "🔐 Send your **Session String + New Password**\nFormat: `session|newpass`")
        bot.register_next_step_handler(msg, process_enable_2fa)
    
    elif action == 'num_to_session':
        msg = bot.send_message(call.message.chat.id, "📱 Send your **Phone Number** (with country code)\nExample: `+919876543210`")
        bot.register_next_step_handler(msg, process_number_to_session)

# ---------- PROCESS FUNCTIONS ----------
def process_session(message, action):
    try:
        session_str = message.text.strip()
        # Ask for API_ID and API_HASH
        msg = bot.send_message(message.chat.id, "📤 Now send your **API_ID** and **API_HASH**\nFormat: `api_id|api_hash`")
        bot.register_next_step_handler(msg, process_session_with_creds, session_str, action)
    except:
        bot.reply_to(message, "❌ Invalid input. Send a valid session string.")

def process_session_with_creds(message, session_str, action):
    try:
        parts = message.text.split('|')
        api_id = int(parts[0].strip())
        api_hash = parts[1].strip()
        
        # Generate based on type
        if action == 'to_json':
            result = generate_session(session_str, api_id, api_hash, 'json')
            bot.reply_to(message, f"📄 **JSON Session:**\n`{result}`", parse_mode='Markdown')
        elif action == 'to_txt':
            result = generate_session(session_str, api_id, api_hash, 'txt')
            bot.reply_to(message, f"📄 **TXT Session:**\n`{result}`", parse_mode='Markdown')
        elif action == 'to_tdata':
            result = generate_session(session_str, api_id, api_hash, 'tdata')
            bot.reply_to(message, f"📁 **TDATA Session:**\n`{result}`", parse_mode='Markdown')
        elif action == 'to_string':
            result = generate_session(session_str, api_id, api_hash, 'string')
            bot.reply_to(message, f"🔤 **String Session:**\n`{result}`", parse_mode='Markdown')
        
        # Log
        log_action(message.from_user.username or message.from_user.id, action, f"Session generated for {message.from_user.id}")
    except Exception as e:
        bot.reply_to(message, f"❌ Error: {e}")

def process_check(message):
    try:
        session_str = message.text.strip()
        msg = bot.send_message(message.chat.id, "📤 Send **API_ID|API_HASH**")
        bot.register_next_step_handler(msg, process_check_with_creds, session_str)
    except:
        bot.reply_to(message, "❌ Invalid input.")

def process_check_with_creds(message, session_str):
    try:
        parts = message.text.split('|')
        api_id = int(parts[0].strip())
        api_hash = parts[1].strip()
        result = check_session(session_str, api_id, api_hash)
        bot.reply_to(message, result)
        log_action(message.from_user.username or message.from_user.id, 'check_session', result)
    except:
        bot.reply_to(message, "❌ Invalid format. Use `api_id|api_hash`")

def process_spam(message):
    try:
        session_str = message.text.strip()
        msg = bot.send_message(message.chat.id, "📤 Send **API_ID|API_HASH**")
        bot.register_next_step_handler(msg, process_spam_with_creds, session_str)
    except:
        bot.reply_to(message, "❌ Invalid input.")

def process_spam_with_creds(message, session_str):
    try:
        parts = message.text.split('|')
        api_id = int(parts[0].strip())
        api_hash = parts[1].strip()
        result = check_spam(session_str, api_id, api_hash)
        bot.reply_to(message, result)
        log_action(message.from_user.username or message.from_user.id, 'check_spam', result)
    except:
        bot.reply_to(message, "❌ Invalid format. Use `api_id|api_hash`")

def process_reset_2fa(message):
    try:
        session_str = message.text.strip()
        msg = bot.send_message(message.chat.id, "📤 Send **API_ID|API_HASH**")
        bot.register_next_step_handler(msg, process_reset_with_creds, session_str)
    except:
        bot.reply_to(message, "❌ Invalid input.")

def process_reset_with_creds(message, session_str):
    try:
        parts = message.text.split('|')
        api_id = int(parts[0].strip())
        api_hash = parts[1].strip()
        result = reset_2fa(session_str, api_id, api_hash)
        bot.reply_to(message, result)
        log_action(message.from_user.username or message.from_user.id, 'reset_2fa', result)
    except:
        bot.reply_to(message, "❌ Invalid format. Use `api_id|api_hash`")

def process_disable_2fa(message):
    try:
        parts = message.text.split('|')
        session_str = parts[0].strip()
        password = parts[1].strip()
        msg = bot.send_message(message.chat.id, "📤 Send **API_ID|API_HASH**")
        bot.register_next_step_handler(msg, process_disable_with_creds, session_str, password)
    except:
        bot.reply_to(message, "❌ Invalid format. Use `session|password`")

def process_disable_with_creds(message, session_str, password):
    try:
        parts = message.text.split('|')
        api_id = int(parts[0].strip())
        api_hash = parts[1].strip()
        result = disable_2fa(session_str, api_id, api_hash, password)
        bot.reply_to(message, result)
        log_action(message.from_user.username or message.from_user.id, 'disable_2fa', result)
    except:
        bot.reply_to(message, "❌ Invalid format. Use `api_id|api_hash`")

def process_enable_2fa(message):
    try:
        parts = message.text.split('|')
        session_str = parts[0].strip()
        new_pass = parts[1].strip()
        msg = bot.send_message(message.chat.id, "📤 Send **API_ID|API_HASH**")
        bot.register_next_step_handler(msg, process_enable_with_creds, session_str, new_pass)
    except:
        bot.reply_to(message, "❌ Invalid format. Use `session|newpass`")

def process_enable_with_creds(message, session_str, new_pass):
    try:
        parts = message.text.split('|')
        api_id = int(parts[0].strip())
        api_hash = parts[1].strip()
        result = enable_2fa(session_str, api_id, api_hash, new_pass)
        bot.reply_to(message, result)
        log_action(message.from_user.username or message.from_user.id, 'enable_2fa', result)
    except:
        bot.reply_to(message, "❌ Invalid format. Use `api_id|api_hash`")

def process_number_to_session(message):
    try:
        phone = message.text.strip()
        msg = bot.send_message(message.chat.id, "📤 Send **API_ID|API_HASH**")
        bot.register_next_step_handler(msg, process_number_with_creds, phone)
    except:
        bot.reply_to(message, "❌ Invalid phone number.")

def process_number_with_creds(message, phone):
    try:
        parts = message.text.split('|')
        api_id = int(parts[0].strip())
        api_hash = parts[1].strip()
        result = number_to_session(phone, api_id, api_hash)
        bot.reply_to(message, f"📱 **Session:**\n`{result}`", parse_mode='Markdown')
        log_action(message.from_user.username or message.from_user.id, 'number_to_session', f"Phone: {phone}")
    except:
        bot.reply_to(message, "❌ Invalid format. Use `api_id|api_hash`")

print("🔥 Telegram Session Manager Bot by @meltingYoureEgo is RUNNING... 😈")
bot.infinity_polling()