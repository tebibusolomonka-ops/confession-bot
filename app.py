import logging
import os
import html
import threading
import time
import asyncio
import gradio as gr
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.constants import ParseMode
from telegram.ext import ApplicationBuilder, ContextTypes, CommandHandler, MessageHandler, filters, CallbackQueryHandler
from telegram.request import HTTPXRequest

# ==========================================
# CONFIGURATION
# ==========================================
BOT_TOKEN = os.environ.get("BOT_TOKEN", "8447059720:AAHkShzpmVKfwJ6gXt0YxYgaNdRm3AXViYY")
ADMIN_USER_ID = 576966336
TARGET_CHANNEL_ID = -1003378966258
# ==========================================

logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

def get_next_confession_number():
    filename = "count.txt"
    try:
        if not os.path.exists(filename):
            with open(filename, "w") as f:
                f.write("0")
        with open(filename, "r+") as f:
            content = f.read().strip()
            current_number = int(content) if content.isdigit() else 0
            new_number = current_number + 1
            f.seek(0)
            f.write(str(new_number))
            f.truncate()
            return new_number
    except Exception as e:
        logger.error(f"Error accessing count file: {e}")
        return 0

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    welcome_text = (
        "👋 <b>Welcome to the Anonymous Confession Bot!</b>\n\n"
        "🔒 Your identity is always hidden.\n\n"
        "⚠️ <b>RULES:</b>\n"
        "1. No real names.\n"
        "2. No hate speech.\n"
        "3. Be respectful.\n\n"
        "<i>Send your text now! I will notify you if it gets approved.</i>"
    )
    await update.message.reply_text(welcome_text, parse_mode=ParseMode.HTML)

async def handle_incoming_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_text = update.message.text
    user_id = update.message.from_user.id
    await update.message.reply_text("✅ Received! Sent to admin for review.")

    keyboard = [
        [
            InlineKeyboardButton("✅ Approve", callback_data=f"approve|{user_id}"),
            InlineKeyboardButton("❌ Reject", callback_data=f"reject|{user_id}")
        ]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    safe_user_text = html.escape(user_text)
    admin_text = f"📢 <b>New Submission</b>\n\n{safe_user_text}"

    await context.bot.send_message(
        chat_id=ADMIN_USER_ID,
        text=admin_text,
        reply_markup=reply_markup,
        parse_mode=ParseMode.HTML
    )

async def handle_approval(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    data = query.data
    action, original_user_id = data.split("|")
    original_message_text = query.message.text
    content_to_post = original_message_text.replace("📢 New Submission", "").strip()

    if action == "approve":
        try:
            confession_number = get_next_confession_number()
            final_post = (
                f"<b>Confession #{confession_number}</b>\n\n"
                f"{content_to_post}\n\n"
                f"#Confessions #Anonymous"
            )
            await context.bot.send_message(chat_id=TARGET_CHANNEL_ID, text=final_post, parse_mode=ParseMode.HTML)
            await query.edit_message_text(text=f"{original_message_text}\n\n✅ <b>POSTED (#{confession_number})</b>", parse_mode=ParseMode.HTML)
            try:
                await context.bot.send_message(chat_id=original_user_id, text=f"🎉 Your confession (#{confession_number}) is live!")
            except:
                pass
        except Exception as e:
            logger.error(f"Error posting: {e}")
            await query.edit_message_text(text=f"❌ Error: {e}")

    elif action == "reject":
        await query.edit_message_text(text=f"{original_message_text}\n\n❌ <b>REJECTED</b>", parse_mode=ParseMode.HTML)
        try:
            await context.bot.send_message(chat_id=original_user_id, text="🚫 Your confession was declined.")
        except:
            pass

def run_telegram_bot():
    try:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        print("🚀 Starting Telegram Bot in background...", flush=True)
        
        # FORCE CLEAN CONNECTION
        # 1. connection_pool_size=8: Keeps connections open to avoid repeated DNS lookups
        # 2. http_version="1.1": Forces older, more stable protocol
        # 3. connect_timeout=20.0: Gives it more time to find the server
        req = HTTPXRequest(
            connection_pool_size=8, 
            http_version="1.1", 
            connect_timeout=20.0, 
            read_timeout=20.0
        )
        
        application = ApplicationBuilder().token(BOT_TOKEN).request(req).build()
        
        application.add_handler(CommandHandler("start", start))
        application.add_handler(MessageHandler(filters.TEXT & (~filters.COMMAND), handle_incoming_message))
        application.add_handler(CallbackQueryHandler(handle_approval))
        
        application.run_polling(stop_signals=None)
    except Exception as e:
        print(f"❌ CRITICAL BOT ERROR: {e}", flush=True)

if __name__ == '__main__':
    threading.Thread(target=run_telegram_bot, daemon=True).start()
    with gr.Blocks() as demo:
        gr.Markdown("# 🤖 Telegram Bot is Running!")
        gr.Markdown("This space is running in Native Gradio Mode.")
    demo.launch()