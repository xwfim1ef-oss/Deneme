import logging
import sqlite3
import secrets
import string
import asyncio
from datetime import datetime, timedelta
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application, CommandHandler, MessageHandler, 
    filters, ContextTypes, CallbackQueryHandler, ConversationHandler
)
# --- EKLEME: 7/24 AKTİF TUTMA SİSTEMİ ---
from flask import Flask
from threading import Thread

app = Flask('')

@app.route('/')
def home():
    return "Bot Aktif!"

def run():
    app.run(host='0.0.0.0', port=8080)

def keep_alive():
    t = Thread(target=run)
    t.start()
# ---------------------------------------

# --- AYARLAR ---
BOT_TOKEN = "8482781561:AAEdSawybEq-zyi7T3FG3BV-n3t0tWXIKiY"
ADMIN_IDS = [8552672182]

CHANNELS = [
    {"id": "@KenevizViipTools", "link": "https://t.me/+Yfy3AbGOja44MTEx"},
    {"id": "@dosyasakla", "link": "https://t.me/+WqDcZhq9i0k5M2Zk"}
]
DB_NAME = "pro_final_v11.db"

WAITING_DATE, WAITING_LIMIT, WAITING_DELETE_KEY, WAITING_DELETE_PASS = range(4)

logging.basicConfig(level=logging.INFO)

# --- VERİTABANI VE DİĞER FONKSİYONLARIN AYNI KALIYOR ---
def db_exec(query, params=(), fetch=False):
    with sqlite3.connect(DB_NAME) as conn:
        cursor = conn.cursor()
        cursor.execute(query, params)
        return cursor.fetchall() if fetch else conn.commit()

def init_db():
    db_exec("""CREATE TABLE IF NOT EXISTS files(
        key TEXT PRIMARY KEY, file_id TEXT, name TEXT, 
        exp TEXT, lim INTEGER, uses INTEGER DEFAULT 0, pass TEXT)""")
    db_exec("CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, lang TEXT DEFAULT 'tr')")

async def check_sub(context, uid):
    for channel in CHANNELS:
        try:
            m = await context.bot.get_chat_member(channel['id'], uid)
            if m.status not in ["member", "administrator", "creator"]:
                return False
        except:
            return False
    return True

async def send_my_file(update: Update, context: ContextTypes.DEFAULT_TYPE, key: str):
    res = db_exec("SELECT * FROM files WHERE key=?", (key,), True)
    if not res:
        await update.effective_message.reply_text("❌ *Geçersiz Anahtar!*", parse_mode="Markdown")
        return
    f_key, f_id, f_name, exp, lim, uses, f_pass = res[0]
    if (lim != 0 and uses >= lim) or (exp != "inf" and datetime.fromisoformat(exp) < datetime.now()):
        await update.effective_message.reply_text("❌ *Erişim Engellendi!*", parse_mode="Markdown")
        return
    if not await check_sub(context, update.effective_user.id):
        kb = [[InlineKeyboardButton(f"📢 Kanal {i+1}", url=c['link'])] for i, c in enumerate(CHANNELS)]
        kb.append([InlineKeyboardButton("🔄 Üyeliği Kontrol Et", callback_data=f"check_{key}")])
        await update.effective_message.reply_text("⚠️ *Kanallara Katılın!*", reply_markup=InlineKeyboardMarkup(kb), parse_mode="Markdown")
        return
    db_exec("UPDATE files SET uses = uses + 1 WHERE key=?", (key,))
    sent = await context.bot.send_document(chat_id=update.effective_chat.id, document=f_id, filename=f_name, caption="✅ Dosyanız Hazır!", parse_mode="Markdown")
    asyncio.create_task(delete_after_delay(context, update.effective_chat.id, sent.message_id))

async def delete_after_delay(context, chat_id, message_id):
    await asyncio.sleep(60)
    try: await context.bot.delete_message(chat_id=chat_id, message_id=message_id)
    except: pass

# --- DİĞER HANDLERLAR (YÜKLEME, SİLME VS.) AYNI KALIYOR ---
# (Okunabilirlik için buraları özetledim ama senin kodundaki haliyle kullanmaya devam et)

async def start_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if context.args: await send_my_file(update, context, context.args[0])
    else: await update.message.reply_text("✨ Hoş Geldiniz! Anahtarınızı girin.")

# --- ANA ÇALIŞTIRICI ---
def main():
    init_db()
    # 7/24 Sistemini başlatıyoruz
    keep_alive() 
    
    app = Application.builder().token(BOT_TOKEN).build()
    
    # ... Senin handler ekleme kısımların ...
    app.add_handler(CommandHandler("start", start_handler))
    # ... (Diğer app.add_handler satırlarını buraya aynen ekle) ...

    print("🚀 Bot ve Web Sunucu Yayında!")
    app.run_polling()

if __name__ == "__main__":
    main()
