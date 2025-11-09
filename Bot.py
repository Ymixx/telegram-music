import json
from datetime import datetime
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application, CommandHandler, MessageHandler,
    CallbackQueryHandler, ContextTypes, filters
)

# === НАСТРОЙКИ ===
TOKEN = "7769801030:AAGJfW--tcz6CGbz3FtPTJeI5KYMrNw42_w"      # вставь сюда токен, который выдал BotFather
ADMIN_ID = 5217540952           # твой Telegram ID
DATA_FILE = "suggestions.json"  # файл, где хранятся предложения

# === функции для работы с JSON ===
def load_data():
    try:
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return []

def save_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

# === команда /start ===
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "👋 Привет! Отправь мне аудио (MP3), чтобы предложить его для плейлиста 🎵"
    )

# === команда /list (для админа) ===
async def list_tracks(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.message.from_user
    if user.id != ADMIN_ID:
        await update.message.reply_text("🚫 У тебя нет доступа к этой команде.")
        return

    data = load_data()
    if not data:
        await update.message.reply_text("📭 Пока нет предложенных треков.")
        return

    text = "📀 <b>Список предложенных треков:</b>\n\n"
    for i, s in enumerate(data, 1):
        performer = s.get("performer", "(неизвестен)")
        title = s.get("title", "(без названия)")
        username = s.get("username", "—")
        status = s.get("status", "pending")
        date = s.get("date", "")[:10]

        emoji = {"pending": "⏳", "accepted": "✅", "denied": "❌"}.get(status, "❔")
        text += f"{emoji} <b>{performer}</b> — {title}\n"
        text += f"👤 @{username}\n📅 {date}\nСтатус: {status}\n\n"

    await update.message.reply_text(text, parse_mode="HTML")

# === обработка аудио ===
async def handle_audio(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.message.from_user
    audio = update.message.audio

    if not audio:
        await update.message.reply_text("⚠️ Отправь именно аудиофайл (MP3), не голосовое и не ссылку.")
        return

    data = load_data()

    suggestion = {
        "user_id": user.id,
        "username": user.username,
        "file_id": audio.file_id,
        "title": audio.title or "(без названия)",
        "performer": audio.performer or "(неизвестен)",
        "date": datetime.now().isoformat(),
        "status": "pending"
    }

    data.append(suggestion)
    save_data(data)
    index = len(data) - 1

    keyboard = InlineKeyboardMarkup([
        [
            InlineKeyboardButton("✅ Добавить", callback_data=f"add_{index}"),
            InlineKeyboardButton("❌ Отклонить", callback_data=f"deny_{index}")
        ]
    ])

    await update.message.forward(chat_id=ADMIN_ID)
    await context.bot.send_message(
        chat_id=ADMIN_ID,
        text=f"💽 Новый трек от @{user.username or user.first_name}",
        reply_markup=keyboard
    )

    await update.message.reply_text("✅ Спасибо! Твой трек отправлен на рассмотрение 👀")

# === обработка кнопок (добавить / отклонить) ===
async def button(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    data = load_data()

    try:
        action, index_str = query.data.split("_")
        index = int(index_str)
    except Exception:
        await query.edit_message_text("⚠️ Ошибка обработки данных.")
        return

    if index >= len(data):
        await query.edit_message_text("⚠️ Трек не найден.")
        return

    suggestion = data[index]
    user_id = suggestion["user_id"]
    title = suggestion["title"]
    performer = suggestion["performer"]

    if action == "add":
        suggestion["status"] = "accepted"
        await context.bot.send_message(
            user_id,
            f"🎧 Твой трек «{performer} — {title}» добавлен в плейлист! Спасибо 🙌"
        )
        await query.edit_message_text(f"✅ Трек добавлен: {performer} — {title}")

    elif action == "deny":
        suggestion["status"] = "denied"
        await context.bot.send_message(
            user_id,
            f"❌ Твой трек «{performer} — {title}» не подошёл, но спасибо за предложение!"
        )
        await query.edit_message_text(f"❌ Трек отклонён: {performer} — {title}")

    save_data(data)

# === запуск ===
def main():
    app = Application.builder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("list", list_tracks))
    app.add_handler(MessageHandler(filters.AUDIO, handle_audio))
    app.add_handler(CallbackQueryHandler(button))

    print("🤖 Бот запущен...")
    app.run_polling()

if __name__ == "__main__":
    main()
