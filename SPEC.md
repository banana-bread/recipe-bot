# Recipe Bot Re-Architecture Plan

## Context

The current recipe bot (`recipe-bot.py`, 323 lines) is a monolithic file with several issues that need addressing:

**Problems:**
- Uses `--dangerously-skip-permissions` flag (security risk for production bot with internet access)
- Messy error handling with inconsistent patterns
- Non-standardized logging (some uses logger, some basic prints)
- Hardcoded Notion database schema values in prompt template
- Emoji incorrectly placed in title text instead of page icon property
- Ingredients formatted as list items instead of todos
- Headings not using proper H2 Markdown format
- No dynamic schema fetching - tags/cuisines are static
- Recipes not standardized to consistent serving size

**Goals:**
- Modular architecture with clear separation of concerns
- Explicit `--allowed-tools` permissions: Read, Notion fetch (read schema), Notion create-pages (write recipes)
- Standardized logging across all modules with appropriate levels
- Dynamic Notion schema fetching to auto-detect available tags/cuisines
- Graceful tag skipping when no matches found
- Correct emoji placement in page icon
- Proper Markdown formatting (H2 headings, todo lists)
- Standardize all recipes to 4 servings (scale ingredients, estimate if not specified)

## Proposed Architecture

### File Structure

```
recipe-bot/
├── recipe_bot/                          # New package (clean replacement)
│   ├── __init__.py
│   ├── main.py                          # Entry point (replaces recipe-bot.py)
│   ├── config.py                        # Centralized configuration
│   ├── logging_config.py                # Standard logging setup
│   │
│   ├── handlers/                        # Telegram message handlers
│   │   ├── __init__.py
│   │   ├── photo_handler.py            # Photo batching + handling
│   │   ├── text_handler.py             # URL handling
│   │   └── command_handler.py          # /start command
│   │
│   ├── services/                        # Business logic
│   │   ├── __init__.py
│   │   ├── claude_service.py           # Claude CLI with explicit permissions
│   │   ├── notion_service.py           # Schema fetching + caching
│   │   ├── prompt_builder.py           # Dynamic prompt generation
│   │   └── recipe_processor.py         # Orchestration + error handling
│   │
│   └── utils/                           # Helpers
│       ├── __init__.py
│       ├── file_manager.py             # Temp file operations
│       ├── url_extractor.py            # Notion URL extraction
│       └── batch_manager.py            # Photo batching logic
│
├── requirements.txt                     # Python dependencies
├── start-recipe-bot.sh                  # Updated to run new entry point
└── view-bot-logs.sh                     # No changes needed
```

## Implementation Plan

### Phase 1: Foundation & Utilities

**Purpose**: Set up package structure and extract utility functions with no breaking changes.

**`recipe_bot/logging_config.py`**
- Create `setup_logging()` function that configures both file and console handlers
- **Log file location**: `~/code/scripts/recipe-bot.log`
- Format: `YYYY-MM-DD HH:MM:SS [LEVEL] [module.name] message`
- Log levels:
  - DEBUG: Schema caching, batch timers, temp file ops
  - INFO: User interactions, processing start/end
  - WARNING: Missing URLs, cleanup failures
  - ERROR: Claude failures, subprocess errors
  - CRITICAL: Startup failures, missing env vars

**`recipe_bot/utils/url_extractor.py`**
- Extract existing URL extraction logic (regex from line 118)
- Function: `extract_notion_url(text: str) -> str | None`

**`recipe_bot/utils/file_manager.py`**
- Class to handle temp directory creation/cleanup
- Methods: `download_photos()`, `cleanup_temp_dir()`
- Always cleanup in finally blocks (log warnings, don't crash)

**`recipe_bot/utils/batch_manager.py`**
- Extract photo batching logic (lines 103, 228-253)
- Maintain 5-second timer with asyncio
- Use defaultdict pattern: `{'photos': [], 'timer': None}`

### Phase 2: Service Layer - Permissions Fix

**`recipe_bot/services/claude_service.py`**
- Class `ClaudeService` to execute Claude CLI with explicit permissions
- **ALLOWED_TOOLS**:
  - `Read` - Read recipe image files from temp directory
  - `mcp__claude_ai_Notion__notion-fetch` - Fetch database schema (read-only)
  - `mcp__claude_ai_Notion__notion-create-pages` - Write recipes to Notion (write access)
- Method `run_prompt(prompt, timeout=180)`
- Command format: `['claude', '-p', '--allowed-tools', 'Read mcp__claude_ai_Notion__notion-fetch mcp__claude_ai_Notion__notion-create-pages', prompt]`
- Log exit codes and stderr

### Phase 3: Notion Schema Integration

**`recipe_bot/services/notion_service.py`**
- Class `NotionSchemaService` with lazy-load caching
- Constants: DATASOURCE_ID = `f27453c0-0841-4b64-a6c8-314aaeb2270f`, CACHE_TTL = 86400
- Methods:
  - `get_schema()` - Returns dict with 'tags' and 'cuisines' lists
  - `_fetch_schema()` - Uses claude_service to invoke notion-fetch MCP tool
  - `_fallback_schema()` - Returns hardcoded defaults if fetch fails
- Cache strategy: Store in memory with timestamp, check TTL before returning
- Error handling: Log warning on fetch failure, use fallback

### Phase 4: Dynamic Prompt Builder

**`recipe_bot/services/prompt_builder.py`**
- Class `PromptBuilder` that takes notion_service as dependency
- Method `build_recipe_prompt(file_refs)` returns formatted prompt string
- **Key changes from current template**:
  - Instructions for emoji in Icon property (NOT Name/title)
  - Ingredients formatted as todos: `- [ ] 200g ingredient`
  - Headings formatted as: `## Ingredients` and `## Instructions`
  - **Standardize to 4 servings**: Scale all ingredient quantities to 4 servings. If servings not specified in recipe, estimate original serving size then scale to 4
  - Always set Servings property to 4
  - Tag rules filtered to only available tags from schema
  - Explicit "skip Tags if no matches" instruction
  - Cuisine list dynamically generated from schema
- Reuse tag rule definitions from lines 81-95
- Reuse metric conversion rules from lines 52-56

### Phase 5: Orchestration & Error Handling

**`recipe_bot/services/recipe_processor.py`**
- Class `RecipeProcessor` that coordinates all services
- Dependencies: claude_service, notion_service, prompt_builder, file_manager, url_extractor
- Methods:
  - `async process_photos(photos, chat_id)` - Returns result dict
  - `async process_url(url, chat_id)` - Returns result dict
- **Result dict format**: `{'success': bool, 'notion_url': str|None, 'error_type': str|None, 'message': str}`
- **Error categories**:
  - `timeout`: Processing took >180s
  - `cli_missing`: Claude CLI not found
  - `processing`: Claude returned non-zero exit code
  - `unexpected`: Any other exception
- Use try/except/finally pattern, always cleanup temp files

### Phase 6: Handlers & Main Entry Point

**`recipe_bot/handlers/photo_handler.py`**
- Function `handle_photo()` with batch_manager and recipe_processor dependencies
- Reuse existing batching logic (5-second delay)

**`recipe_bot/handlers/text_handler.py`**
- Function `handle_text()` for URL processing
- Check if message starts with http:// or https://

**`recipe_bot/handlers/command_handler.py`**
- Function `start()` for welcome message
- Reuse existing welcome text from lines 125-132

**`recipe_bot/main.py`**
- Main entry point (replaces recipe-bot.py)
- Initialize all services with dependency injection
- Create Telegram Application
- Register handlers
- Start polling

**Update `start-recipe-bot.sh`**
- Change from: `python3 recipe-bot.py`
- Change to: `python3 -m recipe_bot.main`

### Phase 7: Configuration & Documentation

**`recipe_bot/config.py`**
- Centralize all configuration constants:
  - **TELEGRAM_BOT_TOKEN** - Read from `RECIPE_BOT_TOKEN` env variable (no hardcoded secrets)
  - NOTION_DATASOURCE_ID = `f27453c0-0841-4b64-a6c8-314aaeb2270f`
  - LOG_FILE = `~/code/scripts/recipe-bot.log`
  - LOG_LEVEL (from env, default INFO)
  - SCHEMA_CACHE_TTL = 86400
  - PHOTO_BATCH_DELAY = 5
  - CLAUDE_TIMEOUT = 180

**Secrets Management:**
- Telegram bot token: Environment variable `RECIPE_BOT_TOKEN` (current approach, preserved)
- Notion credentials: Handled by Claude CLI's MCP configuration (no bot-level secrets needed)
- No API keys or secrets stored in code or config files

**`requirements.txt`**
- `python-telegram-bot>=20.0`

**`README.md`** (required - setup documentation)
- **Prerequisites**:
  - Python 3.10+
  - Claude CLI installed and authenticated
  - **Notion MCP server configured** (document the setup command with API key)
- **Environment setup**:
  - Setting `RECIPE_BOT_TOKEN` environment variable
  - How to make it persistent in `~/.zshrc`
- **Installation**:
  - `pip install -r requirements.txt`
- **Running the bot**:
  - `./start-recipe-bot.sh`
- **Viewing logs**:
  - `./view-bot-logs.sh` or `tail -f ~/code/scripts/recipe-bot.log`
- **Troubleshooting**:
  - Common errors (missing token, MCP not configured, etc.)

## Critical Files for Implementation

**Services (business logic):**
1. `recipe_bot/services/claude_service.py` - Claude CLI with explicit permissions (Read + Notion read/write)
2. `recipe_bot/services/notion_service.py` - Dynamic schema fetching with 24h TTL cache
3. `recipe_bot/services/prompt_builder.py` - Dynamic prompts with proper formatting (emoji, H2, todos)
4. `recipe_bot/services/recipe_processor.py` - Orchestration with comprehensive error handling

**Infrastructure:**
5. `recipe_bot/logging_config.py` - Standardized logging setup
6. `recipe_bot/config.py` - Centralized configuration
7. `recipe_bot/main.py` - Entry point with dependency injection

**Utilities:**
8. `recipe_bot/utils/file_manager.py` - Temp file handling
9. `recipe_bot/utils/url_extractor.py` - Notion URL extraction
10. `recipe_bot/utils/batch_manager.py` - Photo batching with 5s timer

**Handlers:**
11. `recipe_bot/handlers/photo_handler.py` - Photo message handling
12. `recipe_bot/handlers/text_handler.py` - URL handling
13. `recipe_bot/handlers/command_handler.py` - Command handling

## Code to Reuse from Current Implementation

From `recipe-bot.py`:
- Line 118: URL extraction regex pattern
- Lines 103, 228-253: Photo batching logic with defaultdict and 5-second asyncio timer
- Lines 125-132: Welcome message text for /start command
- Line 27: Log file location (`~/code/scripts/recipe-bot.log`)
- Line 77: Notion datasource ID constant
- Lines 52-56: Metric conversion rules (grams/ml specifications)
- Lines 81-95: Tag rule definitions (Vegetarian, Quick, Curry, etc.)

## Implementation Order & Migration Strategy

**Approach**: Incremental refactoring with clean replacement at end

1. **Phase 1 (Foundation)**: Package structure + utilities → Test existing bot still works
2. **Phase 2 (Permissions)**: Claude service with explicit --allowed-tools → Test recipe processing
3. **Phase 3 (Schema)**: Notion service with caching → Test schema fetching
4. **Phase 4 (Formatting)**: Prompt builder with H2/todos/emoji fixes → Test in Notion
5. **Phase 5 (Orchestration)**: Recipe processor with error handling → Test all error cases
6. **Phase 6 (Handlers)**: Extract handlers + create main.py → Full integration test
7. **Phase 7 (Polish)**: Config + docs → Production ready

**Migration**: After Phase 7, completely replace recipe-bot.py with new structure, update start-recipe-bot.sh

## Verification

### Functional Tests
1. Send single recipe photo → verify Notion page created
2. Send 2-3 photos quickly → verify batched into single recipe
3. Send recipe URL → verify processed correctly
4. Check Notion page:
   - ✅ Emoji in page icon (top-left), NOT in title text
   - ✅ Title is plain text (e.g., "Butter Chicken" not "🍛 Butter Chicken")
   - ✅ Servings property set to 4
   - ✅ Ingredients scaled appropriately for 4 servings
   - ✅ Ingredients formatted as `- [ ] 200g chicken`
   - ✅ Headings formatted as `## Ingredients` and `## Instructions`
   - ✅ Only relevant tags applied (or tags skipped if none match)
   - ✅ Cuisine detected correctly

### Technical Verification
1. Check logs: `tail -f ~/code/scripts/recipe-bot.log`
   - ✅ Standard format: `YYYY-MM-DD HH:MM:SS [LEVEL] [module.name] message`
   - ✅ Appropriate levels (INFO for processing, ERROR for failures)
   - ✅ Context included (chat_id, photo counts)

2. Check permissions: Look for `--allowed-tools` in logs
   - ✅ Should NOT see `--dangerously-skip-permissions`
   - ✅ Should see: `Read mcp__claude_ai_Notion__notion-fetch mcp__claude_ai_Notion__notion-create-pages`

3. Check schema caching:
   - First recipe: should see "Fetching fresh schema from Notion"
   - Second recipe (within 24h): should see "Using cached schema"

4. Test error scenarios:
   - Send invalid URL → verify user gets clear error message
   - Wait >180s → verify timeout handled gracefully
   - Kill Notion MCP → verify fallback to default tags

### Code Quality Checks
- ✅ No `--dangerously-skip-permissions` anywhere in code
- ✅ All modules under 150 lines
- ✅ No hardcoded values (use config.py)
- ✅ Logger used consistently (no print statements)
- ✅ Error handling in try/except with specific messages
- ✅ Temp files always cleaned up (in finally blocks)

## Migration Strategy

**Clean replacement approach** (no backward compatibility):
1. Develop new package alongside existing `recipe-bot.py`
2. Test thoroughly with real recipes
3. Once verified, remove `recipe-bot.py` completely
4. Update `start-recipe-bot.sh` to use new entry point
5. Restart bot: `./start-recipe-bot.sh`

**Rollback plan:**
- If issues arise, can revert git commits
- No data loss (only affects new recipes created during testing)
- Quick recovery since it's single-user bot

## Success Criteria

- ✅ Bot starts and accepts photos/URLs
- ✅ Recipes appear in Notion with correct formatting
- ✅ Emoji in page icon (not title)
- ✅ All recipes standardized to 4 servings with scaled ingredients
- ✅ Ingredients as todos, headings as H2
- ✅ Only available tags applied
- ✅ No `--dangerously-skip-permissions` in code
- ✅ Logs standardized and informative (saved to ~/code/scripts/recipe-bot.log)
- ✅ Errors handled gracefully with clear user messages
- ✅ Schema fetched dynamically and cached
