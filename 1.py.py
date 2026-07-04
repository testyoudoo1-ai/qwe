import logging
import sqlite3
import os
import asyncio

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

# ======================
# НАСТРОЙКИ
# ======================
BOT_TOKEN = "8507342702:AAF6mFeR25bxXUUS1qYbzF3H3G_7cp8UP_0"

CHANNEL_LINK = "https://t.me/+jsNubEq-f7U2ZjE0"
CHANNEL_ID = -1003545128797

ADMIN_IDS = [5035408954]

# ======================
# SETUP
# ======================
logging.basicConfig(
    format="%(asctime)s - %(levelname)s - %(message)s",
    level=logging.INFO
)

if not os.path.exists("photos"):
    os.makedirs("photos")


# ======================
# DB
# ======================
def init_db():
    conn = sqlite3.connect("bot_database.db")
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS bot_photo (
            id INTEGER PRIMARY KEY,
            file_id TEXT,
            file_unique_id TEXT
        )
    """)
    conn.commit()
    conn.close()


def save_photo(file_id, file_unique_id):
    conn = sqlite3.connect("bot_database.db")
    cur = conn.cursor()
    cur.execute("DELETE FROM bot_photo")
    cur.execute(
        "INSERT INTO bot_photo (file_id, file_unique_id) VALUES (?, ?)",
        (file_id, file_unique_id)
    )
    conn.commit()
    conn.close()


def get_photo():
    conn = sqlite3.connect("bot_database.db")
    cur = conn.cursor()
    cur.execute("SELECT file_id FROM bot_photo LIMIT 1")
    row = cur.fetchone()
    conn.close()
    return row[0] if row else None


# ======================
# SAFE CHECK (FIX TIMEOUT)
# ======================
async def safe_check_member(context, user_id):
    try:
        return await asyncio.wait_for(
            context.bot.get_chat_member(CHANNEL_ID, user_id),
            timeout=10
        )
    except Exception as e:
        logging.warning(f"check member failed: {e}")
        return None


# ======================
# START
# ======================
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user

    member = await safe_check_member(context, user.id)

    if member and member.status in ["member", "administrator", "creator"]:
        await send_main_message(update, context)
    else:
        await show_subscription(update, context)


async def send_main_message(update, context):
    user = update.effective_user
    photo = get_photo()

    text = f"✅ Привет, {user.first_name}! Доступ открыт!"

    if photo:
        await update.message.reply_photo(photo=photo, caption=text)
    else:
        await update.message.reply_text(text)


async def show_subscription(update, context):
    user = update.effective_user

    keyboard = [
        [InlineKeyboardButton("📢 КАНАЛ", url=CHANNEL_LINK)],
        [InlineKeyboardButton("✅ Я ПОДПИСАЛСЯ", callback_data="check_sub")]
    ]

    photo = get_photo()

    caption = (
        f"Привет, {user.first_name}!\n\n"
        "Подпишись на канал чтобы получить доступ👇"
    )

    markup = InlineKeyboardMarkup(keyboard)

    if photo:
        await update.message.reply_photo(photo=photo, caption=caption, reply_markup=markup)
    else:
        await update.message.reply_text(caption, reply_markup=markup)


# ======================
# CALLBACK
# ======================
async def check_subscription(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    user_id = query.from_user.id

    member = await safe_check_member(context, user_id)

    if member and member.status in ["member", "administrator", "creator"]:
        await query.message.delete()
        await query.message.reply_text("✅ Доступ открыт!")
    else:
        await query.answer("❌ Ты не подписался", show_alert=True)


# ======================
# ADMIN PHOTO
# ======================
async def setphoto_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id not in ADMIN_IDS:
        await update.message.reply_text("❌ нет прав")
        return

    await update.message.reply_text("📸 отправь фото")


async def handle_photo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id not in ADMIN_IDS:
        return

    photo = update.message.photo[-1]

    save_photo(photo.file_id, photo.file_unique_id)

    await update.message.reply_text("✅ фото сохранено")


# ======================
# HELP
# ======================
async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "/start\n/help\n/setphoto"
    )


# ======================
# MAIN
# ======================
def main():
    init_db()

    app = Application.builder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CommandHandler("setphoto", setphoto_command))
    app.add_handler(MessageHandler(filters.PHOTO, handle_photo))
    app.add_handler(CallbackQueryHandler(check_subscription))

    print("BOT STARTED")

    app.run_polling(
        drop_pending_updates=True
    )


if __name__ == "__main__":
    main()
