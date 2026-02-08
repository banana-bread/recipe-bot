"""Photo message handler with batching."""
import asyncio
import logging

from telegram import Update
from telegram.ext import ContextTypes

logger = logging.getLogger(__name__)


async def handle_photo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle incoming photo messages with batching.

    Args:
        update: Telegram update object
        context: Bot context
    """
    chat_id = update.message.chat_id
    logger.info(f"Received photo from chat {chat_id}")

    # Get services from context
    batch_manager = context.bot_data['batch_manager']
    recipe_processor = context.bot_data['recipe_processor']

    # Get photo
    photo = update.message.photo[-1]
    photo_file = await photo.get_file()

    # Add to batch
    batch = batch_manager.add_photo(chat_id, photo_file)
    logger.info(f"Batch size: {len(batch['photos'])}")

    # Set timer
    async def timer_callback():
        await asyncio.sleep(batch_manager.delay)
        photos = batch_manager.get_batch(chat_id)

        if not photos:
            return

        await context.bot.send_message(
            chat_id=chat_id,
            text=f"⏳ Processing {len(photos)} photo(s)..."
        )

        # Process
        logger.debug(f"Calling recipe_processor.process_photos with {len(photos)} photos")
        result = await recipe_processor.process_photos(photos, context)
        logger.debug(f"process_photos returned: success={result['success']}")

        # Send response
        if result['success']:
            await context.bot.send_message(
                chat_id=chat_id,
                text=f"✅ Recipe uploaded!\n\n{result['notion_url']}"
            )
        else:
            error_msg = result.get('message', 'Unknown error')
            await context.bot.send_message(
                chat_id=chat_id,
                text=f"❌ Error: {error_msg}"
            )

    batch['timer'] = asyncio.create_task(timer_callback())
