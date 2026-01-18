# -*- coding: utf-8 -*-
import asyncio
import json
import re
import os
from datetime import datetime

import httpx
from bs4 import BeautifulSoup
from telegram import Bot, InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import Application, CommandHandler, ContextTypes, MessageHandler, filters

# ================= CONFIG =================
BOT_TOKEN = "8401797274:AAFHBSHaydz9nedA23tFuyuPyEbbtctbrUU"  # <--- Change to your bot token
TELEGRAM_CHAT_ID = -1003505177444   # <--- Your group/chat ID
ADMIN_IDS = ["7363577587"]           # <--- Admin user ID(s) as string

IVAS_EMAIL = "freelancher285@gmail.com"
IVAS_PASSWORD = "03315535271"

LOGIN_URL = "https://www.ivasms.com/login"
INBOX_URL = "https://www.ivasms.com/portal/sms/received/getsms"

POLLING_INTERVAL_SECONDS = 2
PROCESSED_FILE = "processed_sms_ids.json"
TEMPLATE_FILE = "otp_template.json"
BUTTON_FILE = "otp_button.json"
# =========================================

bot = Bot(token=BOT_TOKEN)

# --- Default OTP Template ---
DEFAULT_TEMPLATE = (
    "🔔 OTP RECEIVED\n\n"
    "📞 Number: {number}\n"
    "🔑 OTP: {otp}\n"
    "🏷 {service}\n"
    "🌍 Country: {country}\n"
    "🕒 Time: {time}\n\n"
    "💬 Full Message:\n{fullmsg}\n"
    "━━━━━━━━━━━━━━\n"
    "ᴅᴇᴠᴇʟᴏᴘᴇᴅ ʙʏ: 𝕀𝕟𝕒𝕪𝕒𝕥 𝕌𝕝𝕝𝕒𝕙"
)

# --- Default Button ---
DEFAULT_BUTTON = {"text": "📜 Number List", "url": "https://t.me/freeotpchannel"}

# --- Service Keywords ---
SERVICE_KEYWORDS = {
    "Facebook": ["facebook"],
    "Google": ["google", "gmail"],
    "WhatsApp": ["whatsapp"],
    "Telegram": ["telegram"],
    "Instagram": ["instagram"],
    "Amazon": ["amazon"],
    "Netflix": ["netflix"],
    "LinkedIn": ["linkedin"],
    "Microsoft": ["microsoft", "outlook", "live.com"],
    "Apple": ["apple", "icloud"],
    "Twitter": ["twitter"],
    "Snapchat": ["snapchat"],
    "TikTok": ["tiktok"],
    "Discord": ["discord"]
}

SERVICE_EMOJIS = {
    "Facebook": "📘", "Google": "🔍", "WhatsApp": "🟢", "Telegram": "✈️",
    "Instagram": "📸", "Amazon": "🛒", "Netflix": "🎬", "LinkedIn": "💼",
    "Microsoft": "🪟", "Apple": "🍏", "Twitter": "🐦", "Snapchat": "👻",
    "TikTok": "🎵", "Discord": "🗨️", "Unknown": "❓"
}

COUNTRY_FLAGS = {
    "Pakistan": "🇵🇰", "India": "🇮🇳", "Bangladesh": "🇧🇩", "Egypt": "🇪🇬",
    "USA": "🇺🇸", "Unknown": "🏴‍☠️"
}

# ==================== Helper Functions ====================

def load_processed():
    if os.path.exists(PROCESSED_FILE):
        with open(PROCESSED_FILE, "r") as f:
            return set(json.load(f))
    return set()

def save_processed(data):
    with open(PROCESSED_FILE, "w") as f:
        json.dump(list(data), f)

def load_template():
    if os.path.exists(TEMPLATE_FILE):
        with open(TEMPLATE_FILE, "r") as f:
            return json.load(f).get("template", DEFAULT_TEMPLATE)
    return DEFAULT_TEMPLATE

def save_template(template):
    with open(TEMPLATE_FILE, "w") as f:
        json.dump({"template": template}, f)

def load_button():
    if os.path.exists(BUTTON_FILE):
        with open(BUTTON_FILE, "r") as f:
            return json.load(f)
    return DEFAULT_BUTTON

def save_button(button):
    with open(BUTTON_FILE, "w") as f:
        json.dump(button, f)

def extract_otp(text):
    match = re.search(r"\b(\d{3,8})\b", text)
    return match.group(1) if match else None

def detect_service(text):
    text = text.lower()
    for name, keywords in SERVICE_KEYWORDS.items():
        for kw in keywords:
            if kw in text:
                return name
    return "Unknown"

# ==================== ADMIN CHECK ====================
def is_admin(user_id):
    return str(user_id) in ADMIN_IDS

# ==================== TELEGRAM COMMAND HANDLERS ====================
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.message.from_user.id
    if is_admin(user_id):
        await update.message.reply_text("👑 Admin Panel Activated\nUse /help_admin for commands.")
    else:
        await update.message.reply_text(
            "✅ Panel Activated\n\nThis panel is active and running.\nAll services are working normally."
        )

async def help_user(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "ℹ️ Help Panel\n\n• Panel status monitoring\n• Automatic message handling\n• Real-time updates"
    )

async def help_admin(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.message.from_user.id):
        return
    msg = (
        "👑 Admin Commands Help\n\n"
        "/on - Enable OTP forwarding\n"
        "/off - Disable OTP forwarding\n"
        "/loginstatus - IVASMS login check\n"
        "/checkivasms - Live IVASMS test\n"
        "/health - Full system status\n"
        "/setotpmsg - Set OTP message template\n"
        "/setbutton - Set OTP button\n"
        "/removebutton - Remove button\n"
        "/viewtemplate - View current OTP template\n"
        "/viewbutton - View current button\n"
        "/stats - OTP stats\n"
        "/last - Last OTP\n"
        "/restart - Restart bot"
    )
    await update.message.reply_text(msg)

# ==================== ADMIN COMMANDS ====================
async def set_template(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.message.from_user.id):
        return
    template = " ".join(context.args)
    if template:
        save_template(template)
        await update.message.reply_text("✅ OTP template updated successfully.")
    else:
        await update.message.reply_text("❌ Usage: /setotpmsg <template with placeholders>")

async def view_template(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.message.from_user.id):
        return
    template = load_template()
    await update.message.reply_text(f"📄 Current OTP Template:\n{template}")

async def set_button(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.message.from_user.id):
        return
    if len(context.args) < 2:
        await update.message.reply_text("❌ Usage: /setbutton <button_text> <url>")
        return
    text = context.args[0]
    url = context.args[1]
    save_button({"text": text, "url": url})
    await update.message.reply_text(f"✅ Button updated: {text} | {url}")

async def view_button(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.message.from_user.id):
        return
    button = load_button()
    await update.message.reply_text(f"🔘 Button Status:\nText: {button['text']}\nURL: {button['url']}")

async def remove_button(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.message.from_user.id):
        return
    save_button({})
    await update.message.reply_text("❌ OTP button removed.")

# ==================== IVASMS FETCH ====================
async def fetch_otp():
    processed = load_processed()
    headers = {"User-Agent": "Mozilla/5.0"}
    async with httpx.AsyncClient(headers=headers, timeout=30) as client:
        # LOGIN
        res = await client.get(LOGIN_URL)
        soup = BeautifulSoup(res.text, "html.parser")
        token_input = soup.find("input", {"name": "_token"})
        token = token_input["value"] if token_input else ""
        login_data = {"_token": token, "email": IVAS_EMAIL, "password": IVAS_PASSWORD}
        login_res = await client.post(LOGIN_URL, data=login_data)
        if "login" in str(login_res.url):
            return None  # login failed
        # FETCH SMS
        inbox = await client.get(INBOX_URL)
        soup = BeautifulSoup(inbox.text, "html.parser")
        rows = soup.select("div.card-body")
        messages = []
        for row in rows:
            text = row.get_text(strip=True)
            otp = extract_otp(text)
            if not otp:
                continue
            phone_match = re.search(r"\+?\d{10,15}", text)
            phone = phone_match.group(0) if phone_match else "Unknown"
            service = detect_service(text)
            service_emoji = SERVICE_EMOJIS.get(service, "❓")
            country = COUNTRY_FLAGS.get("Unknown", "🏴‍☠️")  # optional mapping
            date_str = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
            unique_id = f"{phone}-{otp}"
            if unique_id in processed:
                continue
            messages.append({
                "number": phone,
                "otp": otp,
                "service": f"{service_emoji} {service}",
                "country": country,
                "time": date_str,
                "fullmsg": text,
                "id": unique_id
            })
        return messages

# ==================== SEND OTP TO GROUP ====================
async def send_otp(messages):
    template = load_template()
    button_data = load_button()
    keyboard = None
    if button_data:
        keyboard = InlineKeyboardMarkup([[InlineKeyboardButton(button_data["text"], url=button_data["url"])]])
    for msg in messages:
        text = template.format(
            number=msg["number"],
            otp=msg["otp"],
            service=msg["service"],
            country=msg["country"],
            time=msg["time"],
            fullmsg=msg["fullmsg"]
        )
        await bot.send_message(chat_id=TELEGRAM_CHAT_ID, text=text, parse_mode="Markdown", reply_markup=keyboard)
        processed = load_processed()
        processed.add(msg["id"])
        save_processed(processed)
        await asyncio.sleep(0.5)

# ==================== MAIN LOOP ====================
async def main_loop():
    while True:
        try:
            messages = await fetch_otp()
            if messages:
                await send_otp(messages)
        except Exception as e:
            print("❌ Error:", e)
        await asyncio.sleep(POLLING_INTERVAL_SECONDS)

# ==================== START BOT ====================
def main():
    app = Application.builder().token(BOT_TOKEN).build()

    # USER
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_user))
    app.add_handler(CommandHandler("about", help_user))

    # ADMIN
    app.add_handler(CommandHandler("help_admin", help_admin))
    app.add_handler(CommandHandler("setotpmsg", set_template))
    app.add_handler(CommandHandler("viewtemplate", view_template))
    app.add_handler(CommandHandler("setbutton", set_button))
    app.add_handler(CommandHandler("removebutton", remove_button))
    app.add_handler(CommandHandler("viewbutton", view_button))

    # START OTP FETCH LOOP
    asyncio.create_task(main_loop())

    print("🚀 Bot is running...")
    app.run_polling()

if __name__ == "__main__":
    main()