import os
import logging
import yt_dlp

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    ContextTypes,
    filters
)

logging.basicConfig(level=logging.INFO)

# ✅ FIXED: use environment variable (Railway safe)
TOKEN = os.environ.get("8682971606:AAEYLGSdoPwI743tU4Wp6GeTiFC6HHUM5S8")

# Store URL temporarily
user_data = {}


# ---------- START ----------
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Send me a video link 🎥")


# ---------- RECEIVE LINK ----------
async def handle_link(update: Update, context: ContextTypes.DEFAULT_TYPE):
    url = update.message.text
    user_data[update.effective_chat.id] = url

    keyboard = [
        [InlineKeyboardButton("🎬 Best Quality", callback_data="best")],
        [InlineKeyboardButton("📺 720p", callback_data="720")],
        [InlineKeyboardButton("📱 360p", callback_data="360")]
    ]

    await update.message.reply_text(
        "Choose quality:",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


# ---------- DOWNLOAD FUNCTION ----------
def download_video(url, quality):
    if quality == "best":
        fmt = "bestvideo+bestaudio/best"
    else:
        fmt = f"bestvideo[height<={quality}]+bestaudio/best[height<={quality}]"

    ydl_opts = {
        "format": fmt,
        "merge_output_format": "mp4",
        "outtmpl": "temp_video.%(ext)s",
        "noplaylist": True,
        "quiet": True,
        "socket_timeout": 30
    }

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=True)
        filename = ydl.prepare_filename(info)

    if not filename.endswith(".mp4"):
        filename = filename.rsplit(".", 1)[0] + ".mp4"

    return filename


# ---------- BUTTON HANDLER ----------
async def button_click(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    chat_id = query.message.chat_id
    url = user_data.get(chat_id)

    if not url:
        await query.edit_message_text("Send a new link first.")
        return

    quality = query.data

    await query.edit_message_text("Downloading... ⬇️")

    try:
        file_path = download_video(url, quality)

        await query.message.reply_text("Uploading... 📤")

        with open(file_path, "rb") as f:
            await query.message.reply_video(
                video=f,
                supports_streaming=True
            )

        # 🧹 DELETE AFTER SENDING
        if os.path.exists(file_path):
            os.remove(file_path)

        await query.message.reply_text("Done ✅")

    except Exception as e:
        await query.message.reply_text(f"Error: {e}")


# ---------- MAIN ----------
def main():
    # ✅ FIXED: safer startup check
    if not TOKEN:
        raise ValueError("BOT_TOKEN is not set in environment variables")

    app = ApplicationBuilder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_link))
    app.add_handler(CallbackQueryHandler(button_click))

    print("Bot running...")
    app.run_polling()


if __name__ == "__main__":
    main()