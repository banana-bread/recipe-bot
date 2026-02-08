"""Command handlers for bot commands."""
import logging

from telegram import Update
from telegram.ext import ContextTypes

logger = logging.getLogger(__name__)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /start command.

    Args:
        update: Telegram update object
        context: Bot context
    """
    logger.info(f"User {update.message.chat_id} started bot")
    await update.message.reply_text(
        "👋 Hi! I'm your Recipe Bot!\n\n"
        "Send me a photo of a recipe and I'll:\n"
        "📸 Format it with metric measurements\n"
        "🍽️ Standardize to 4 servings\n"
        "📚 Upload it to your Notion database\n"
        "🔗 Send you the link\n\n"
        "Just send me a photo to get started!"
    )
