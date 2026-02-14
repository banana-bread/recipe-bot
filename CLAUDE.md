# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

Please keep your replies extremely concise and focus on conveying the key information. No unneccessary fluff, no long code snippets.

## Project Overview

This is a Telegram bot that receives recipe photos or URLs, formats them using Claude AI via the `claude -p` CLI, and uploads them to a Notion database. The bot is designed to run as a long-lived daemon process with a modular architecture.

## Architecture

**Core Flow:**
1. User sends recipe photo(s) or URL to Telegram bot
2. Bot batches photos (5-second delay to group multiple photos)
3. Bot downloads photos to temp directory
4. Bot calls `claude -p --dangerously-skip-permissions` with dynamic recipe formatting prompt
5. Claude processes images/URL, formats recipe, and uploads to Notion via MCP
6. Bot extracts Notion URL from output and sends to user

**Modular Structure:**
```
recipe_bot/
├── config.py                    # All configuration constants
├── logging_config.py            # Logging setup
├── main.py                      # Entry point with dependency injection
├── handlers/                    # Telegram message handlers
│   ├── command_handler.py       # /start command
│   ├── photo_handler.py         # Photo batching logic
│   └── text_handler.py          # URL processing
├── services/                    # Business logic
│   ├── claude_service.py        # Claude CLI execution with auto-permissions
│   ├── notion_service.py        # Schema fetching & caching (1-hour TTL)
│   ├── prompt_builder.py        # Dynamic prompt generation
│   └── recipe_processor.py      # Recipe processing orchestration
└── utils/                       # Utilities
    ├── batch_manager.py         # Photo batching with timers
    ├── file_manager.py          # File download & cleanup
    └── url_extractor.py         # URL extraction from output
```

**Security:**
- Uses `--dangerously-skip-permissions` (required for daemon - no interactive approval)
- Prompts are controlled and only process user-submitted recipe images
- MCP tools limited to Notion read/write operations

**Key Features:**
- Dynamic schema fetching from Notion database (cached for 1 hour)
- Always standardizes recipes to 4 servings with ingredient scaling
- Comprehensive error handling (timeout, CLI missing, processing errors)
- Proper cleanup (temp files deleted in finally blocks)

## Running the Bot

**Start the bot:**
```bash
./start-recipe-bot.sh
# Or directly:
python3 -m recipe_bot.main
```

**View logs:**
```bash
./view-bot-logs.sh           # Last 50 lines
./view-bot-logs.sh tail      # Follow in real-time
# Log file location: ~/code/scripts/recipe-bot.log
```

## Environment Setup

**Required:**
- `RECIPE_BOT_TOKEN`: Telegram bot token (must be exported in environment)
- `claude` CLI installed and authenticated
- Notion MCP server configured in Claude CLI
- Python dependencies: `python-telegram-bot`

**Install dependencies:**
```bash
pip3 install python-telegram-bot
```

## Development Notes

**Modifying recipe formatting rules:**
- Edit `recipe_bot/services/prompt_builder.py` → `build_recipe_prompt()` method
- Includes metric conversion rules, Notion property mappings, and tag logic
- Changes take effect immediately on bot restart

**Modifying configuration:**
- Edit `recipe_bot/config.py` for all constants:
  - `NOTION_DATABASE_ID`: Notion database ID (17a76f7c39704ee8b974d60a0bbcd02f)
  - `SCHEMA_CACHE_TTL`: Schema cache duration (3600 seconds = 1 hour)
  - `PHOTO_BATCH_DELAY`: Photo batching delay (5 seconds)
  - `CLAUDE_TIMEOUT`: Claude CLI timeout (180 seconds)
  - `LOG_FILE`: Log file location

**Notion database configuration:**
- Database ID: 17a76f7c39704ee8b974d60a0bbcd02f
- Properties: Icon (emoji), Name (plain text), Servings (always 4), Tags (multi-select), Cuisine
- Tags/cuisines dynamically fetched from database schema (cached 1 hour)
- Fallback schema available if MCP unavailable

**Recipe formatting:**
- Emoji placed in Icon property (NOT in Name field)
- H2 headings: `## Ingredients`, `## Instructions`
- Todo-list ingredients: `- [ ] 200g chicken breast`
- Always standardized to 4 servings with ingredient scaling

**Photo batching logic:**
- Uses 5-second timer to group multiple photos sent together
- Timer resets with each new photo
- Processes batch when timer expires or user stops sending photos
- Implementation: `recipe_bot/utils/batch_manager.py`

**Error handling:**
- Timeout errors (>180s) handled gracefully
- Missing Claude CLI detected and reported
- Processing errors caught and logged
- User receives clear error messages
- Temp files always cleaned up via finally blocks

**Testing:**
- Run service tests: `python3 test_services.py`
- Run verification: `python3 verify_implementation.py`
- Check imports: `python3 -c "import recipe_bot; print('OK')"`

**Original bot:**
- Archived in `archive/recipe-bot.py.backup`
- Migration completed: 2026-02-08
- See `MIGRATION_GUIDE.md` for details
