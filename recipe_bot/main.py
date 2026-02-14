"""Main entry point for the recipe bot."""
import logging
import sys

from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters

from .config import (
    TELEGRAM_BOT_TOKEN,
    NOTION_TOKEN,
    NOTION_DATABASE_ID,
    PHOTO_BATCH_DELAY,
    CLAUDE_TIMEOUT,
    CLAUDE_MODEL,
    LOG_FILE,
)
from .logging_config import setup_logging
from .handlers.command_handler import start
from .handlers.photo_handler import handle_photo
from .handlers.text_handler import handle_text
from .services.claude_service import ClaudeService
from .services.notion_service import NotionService
from .services.prompt_builder import PromptBuilder
from .services.recipe_processor import RecipeProcessor
from .utils.file_manager import FileManager
from .utils.batch_manager import BatchManager


def main():
    """Initialize services, setup bot, and start polling."""
    setup_logging()
    logger = logging.getLogger(__name__)

    logger.info("=" * 60)
    logger.info("Starting Recipe Bot")
    logger.info(f"Log file: {LOG_FILE}")

    if not TELEGRAM_BOT_TOKEN:
        logger.critical("RECIPE_BOT_TOKEN not set")
        sys.exit(1)

    if not NOTION_TOKEN:
        logger.critical("NOTION_TOKEN not set")
        sys.exit(1)

    # Initialize services
    logger.info("Initializing services...")
    file_manager = FileManager()
    batch_manager = BatchManager(delay=PHOTO_BATCH_DELAY)
    claude_service = ClaudeService(timeout=CLAUDE_TIMEOUT, model=CLAUDE_MODEL)
    prompt_builder = PromptBuilder()
    notion_service = NotionService(token=NOTION_TOKEN, database_id=NOTION_DATABASE_ID)
    recipe_processor = RecipeProcessor(
        claude_service=claude_service,
        prompt_builder=prompt_builder,
        file_manager=file_manager,
        notion_service=notion_service,
    )

    # Create application
    application = Application.builder().token(TELEGRAM_BOT_TOKEN).build()

    # Store services in bot_data
    application.bot_data['batch_manager'] = batch_manager
    application.bot_data['recipe_processor'] = recipe_processor

    # Register handlers
    application.add_handler(CommandHandler("start", start))
    application.add_handler(MessageHandler(filters.PHOTO, handle_photo))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text))

    # Start polling
    logger.info("Bot running!")
    logger.info("=" * 60)
    application.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
