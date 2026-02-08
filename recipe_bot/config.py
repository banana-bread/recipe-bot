"""Configuration constants and environment variables."""
import os
from pathlib import Path

# Telegram
TELEGRAM_BOT_TOKEN = os.getenv('RECIPE_BOT_TOKEN')

# Notion
NOTION_DATASOURCE_ID = 'f27453c0-0841-4b64-a6c8-314aaeb2270f'

# Logging
LOG_FILE = Path.home() / 'code/scripts/recipe-bot.log'
LOG_LEVEL = 'DEBUG'

# Caching
SCHEMA_CACHE_TTL = 3600  # 1 hour in seconds

# Bot behavior
PHOTO_BATCH_DELAY = 5  # seconds
CLAUDE_TIMEOUT = 180  # seconds

# Claude CLI
ALLOWED_TOOLS = ['mcp__claude_ai_Notion__notion-create-pages']
