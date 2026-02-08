"""Text message handler for recipe URLs."""
import logging

from telegram import Update
from telegram.ext import ContextTypes

logger = logging.getLogger(__name__)


async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle incoming text messages (recipe URLs).

    Args:
        update: Telegram update object
        context: Bot context
    """
    text = update.message.text
    logger.info(f"Received text: {text[:100]}")

    # Check if URL
    if not (text.startswith('http://') or text.startswith('https://')):
        await update.message.reply_text(
            "⚠️ Please send:\n📸 Recipe photo(s)\n🔗 Recipe URL"
        )
        return

    # Process URL
    recipe_processor = context.bot_data['recipe_processor']
    await update.message.reply_text("⏳ Processing recipe URL...")

    result = await recipe_processor.process_url(text)

    if result['success']:
        await update.message.reply_text(
            f"✅ Recipe uploaded!\n\n{result['notion_url']}"
        )
    else:
        error_msg = result.get('message', 'Unknown error')
        await update.message.reply_text(f"❌ Error: {error_msg}")
