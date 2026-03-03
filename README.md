# Recipe Bot

A Telegram bot that turns recipe photos or URLs into formatted Notion database entries using Claude AI.

![Recipe in Notion](screenshot.png)

## What it does

1. Send a recipe photo (or multiple) or a URL to the Telegram bot
2. The bot batches photos sent in quick succession (5-second window)
3. Claude AI parses and formats the recipe — standardizing to 4 servings, converting to metric, tagging by cuisine
4. The recipe is uploaded directly to a Notion database via MCP
5. The bot replies with the Notion page URL

## Stack

- **Python** — bot runtime
- **python-telegram-bot** — Telegram API
- **Claude CLI** (`claude -p`) — recipe parsing and formatting
- **Notion MCP** — writes structured data to Notion

## Architecture

```
recipe_bot/
├── config.py               # Constants (database ID, timeouts, etc.)
├── main.py                 # Entry point
├── handlers/               # Telegram message handlers (commands, photos, URLs)
├── services/               # Business logic (Claude, Notion, prompt building)
└── utils/                  # Batch manager, file manager, URL extractor
```

## Setup

**Requirements:**
- Python 3.x
- `claude` CLI installed and authenticated
- Notion MCP server configured in Claude CLI
- A Telegram bot token

```bash
pip install -r requirements.txt
export RECIPE_BOT_TOKEN=your_telegram_bot_token
python3 -m recipe_bot.main
```

## Notable design decisions

- **Claude CLI as subprocess** — the bot shells out to `claude -p --dangerously-skip-permissions` rather than calling the API directly, enabling MCP tool access (Notion read/write) without managing tool execution in the bot itself
- **Dynamic Notion schema** — tags and cuisine options are fetched live from the Notion database and cached for 1 hour, keeping the prompt in sync without code changes
- **Photo batching** — a 5-second timer groups multiple photos into a single Claude call, useful when a recipe spans several pages
- **Always 4 servings** — recipes are normalized to 4 servings with ingredient quantities scaled accordingly
