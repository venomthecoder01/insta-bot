import os, threading, glob, re, requests
from flask import Flask
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, CallbackQueryHandler, filters, ContextTypes
import yt_dlp
from gtts import gTTS

TOKEN = os.environ.get("BOT_TOKEN")

web = Flask(__name__)
@web.route('/')
def home():
    return "Insta To Video Live!"
def run_web():
    web.run(host='0.0.0.0', port=int(os.environ.get("PORT", 10000)))
threading.Thread(target=run_web).start()

user_links = {}

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("🔥 Instagram Link -> Video 🔥\n\nBas Insta reel ka link bhej de, video bana dunga!\n\n/voice hello bhai -> Voice bhi bana dunga!")

async def voice_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = " ".join(context.args)
    if not text:
        await update.message.reply_text("Aise likh: /voice hello bhai")
        return
    tts = gTTS(text=text, lang='hi')
    tts.save("voice.mp3")
    await update.message.reply_voice(voice=open("voice.mp3", 'rb'))
    os.remove("voice.mp3")

def clean_url(text):
    # Link me se saaf Insta link nikaalna
    m = re.search(r'https?://(?:www\.)?instagram\.com/(?:reel|reels|p)/[A-Za-z0-9_-]+', text)
    if m:
        return m.group(0) + "/"
    m2 = re.search(r'https?://\S+', text)
    return m2.group(0).split('?')[0] if m2 else None

async def on_link(update: Update, context: ContextTypes.DEFAULT_TYPE):
    url = clean_url(update.message.text)
    if not url:
        return
    user_links[update.effective_user.id] = url
    keyboard = [
        [InlineKeyboardButton("🎬 Video HD", callback_data="video_hd"),
         InlineKeyboardButton("🎬 Video Low", callback_data="video_low")],
        [InlineKeyboardButton("🎵 Audio MP3", callback_data="audio"),
         InlineKeyboardButton("🎙️ Voice Note", callback_data="voice_note")],
    ]
    await update.message.reply_text(f"Instagram Link mil gaya! ✅\n\n`{url}`\n\nKya banau?", reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown")

async def on_button(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    url = user_links.get(query.from_user.id)
    if not url:
        await query.edit_message_text("Link expire, dobara bhej.")
        return
    choice = query.data
    await query.edit_message_text("📥 Insta Video Download kar raha hu... 🔥")
    try:
        for f in glob.glob("dl.*"):
            try: os.remove(f)
            except: pass
        
        # Instagram ke liye 2 tarika - pehla yt-dlp, fail hua to ddinstagram
        success = False
        last_err = ""
        tries = []
        if "instagram.com" in url:
            # Try 1: yt-dlp normal
            # Try 2: ddinstagram wala link
            shortcode = url.split("/")[4] if len(url.split("/")) > 4 else ""
            tries = [url, f"https://www.ddinstagram.com/reel/{shortcode}/"]
        else:
            tries = [url]

        filename = None
        title = "Instagram Video"
        for try_url in tries:
            try:
                if choice in ["audio", "voice_note"]:
                    ydl_opts = {'outtmpl': 'dl.%(ext)s', 'format': 'bestaudio/best', 'quiet': True, 'noplaylist': True, 'postprocessors': [{'key': 'FFmpegExtractAudio', 'preferredcodec': 'mp3'}], 'http_headers': {'User-Agent': 'Mozilla/5.0 (iPhone; CPU iPhone OS 16_6 like Mac OS X)'}}
                elif choice == "video_low":
                    ydl_opts = {'outtmpl': 'dl.%(ext)s', 'format': 'worst[ext=mp4]/worst', 'quiet': True, 'noplaylist': True, 'http_headers': {'User-Agent': 'Mozilla/5.0 (iPhone; CPU iPhone OS 16_6 like Mac OS X)'}}
                else:
                    ydl_opts = {'outtmpl': 'dl.%(ext)s', 'format': 'best[ext=mp4][filesize<50M]/best[ext=mp4]/best', 'quiet': True, 'noplaylist': True, 'retries': 3, 'http_headers': {'User-Agent': 'Mozilla/5.0 (iPhone; CPU iPhone OS 16_6 like Mac OS X)'}}
                with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                    info = ydl.extract_info(try_url, download=True)
                    title = info.get('title', 'Instagram Video')[:60]
                files = glob.glob("dl.*")
                if files:
                    filename = files[0]
                    success = True
                    break
            except Exception as e:
                last_err = str(e)
                continue

        if not success:
            raise Exception(last_err)

        await query.edit_message_text("📤 Bhej raha hu...")
        if choice == "audio":
            await query.message.reply_audio(audio=open(filename, 'rb'), title=title, caption=f"🎵 {title}")
        elif choice == "voice_note":
            await query.message.reply_voice(voice=open(filename, 'rb'), caption=f"🎙️ {title}")
        else:
            await query.message.reply_video(video=open(filename, 'rb'), caption=f"🔥 {title}", supports_streaming=True)
        os.remove(filename)
        await query.edit_message_text("✅ Ho gaya! Aur Insta link bhej.")
    except Exception as e:
        print(e)
        await query.edit_message_text("❌ Instagram ne ye reel block kar di hai.\n\nYe try kar:\n1. Public reel bhej (private account ki nahi)\n2. Link me se `?` ke baad wala hata ke bhej\n3. YouTube Shorts bhej, wo 100% chalega")

app = Application.builder().token(TOKEN).build()
app.add_handler(CommandHandler("start", start))
app.add_handler(CommandHandler("voice", voice_cmd))
app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, on_link))
app.add_handler(CallbackQueryHandler(on_button))
app.run_polling()
