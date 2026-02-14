"""Configuration constants and environment variables."""
import os
from pathlib import Path

# Telegram
TELEGRAM_BOT_TOKEN = os.getenv('RECIPE_BOT_TOKEN')

# Notion
NOTION_TOKEN = os.getenv('NOTION_TOKEN')
NOTION_DATABASE_ID = '17a76f7c39704ee8b974d60a0bbcd02f'
NOTION_TAGS = ['Vegetarian', 'Vegan', 'Quick', 'Curry', 'Comfort Food',
               'Healthy', 'Chicken', 'Beef', 'Pork', 'Lamb', 'Fish',
               'Seafood', 'Tofu', 'Eggs']
NOTION_CUISINES = ['Indian', 'Thai', 'Chinese', 'Italian', 'Mexican', 'Other']

# Logging
LOG_FILE = Path.home() / 'code/scripts/recipe-bot.log'
LOG_LEVEL = 'DEBUG'

# Bot behavior
PHOTO_BATCH_DELAY = 5  # seconds
CLAUDE_TIMEOUT = 180  # seconds

# Claude CLI
CLAUDE_MODEL = 'claude-sonnet-4-5-20250929'
