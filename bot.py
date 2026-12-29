import os, threading
from flask import Flask
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes
import yt_dlp

TOKEN = os.environ.get("BOT_TOKEN")

web = Flask(__name__)
@web.route('/')
def home():
    return "ReelUstaad is Live!"
def run_web():
    web.run(host='0.0.0.0', port=int(os.environ.get("PORT", 10000)))
threading.Thread(target=run_web).start()

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Link bhej de bhai, Video + Voice dono ke saath bhejunga! 🎬")

async def download(update: Update, context: ContextTypes.DEFAULT_TYPE):
    url = update.message.text.strip()
    if "http" not in url:
        return
    await update.message.reply_text("Download kar raha hu... ruk ja 🔥")
    try:
        # Pura code - Video + Audio ek saath MP4 me
        ydl_opts = {
            'outtmpl': 'video.%(ext)s',
            'format': 'bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best',
            'merge_output_format': 'mp4',
            'quiet': True,
            'noplaylist': True,
        }
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)
            filename = ydl.prepare_filename(info)
            # Agar .webm ya kuch aur bana to .mp4 me badal de
            if not filename.endswith('.mp4'):
                base = os.path.splitext(filename)[0]
                if os.path.exists(base + '.mp4'):
                    filename = base + '.mp4'
        
        await update.message.reply_video(video=open(filename, 'rb'), caption="Ho gaya! 🔥 @ReelUstaad")
        os.remove(filename)
    except Exception as e:
        print(e)
        await update.message.reply_text("Link sahi nahi hai bhai, dobara bhej!")

app = Application.builder().token(TOKEN).build()
app.add_handler(CommandHandler("start", start))
app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, download))
app.run_polling()
