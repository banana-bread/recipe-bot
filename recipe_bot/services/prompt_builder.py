"""Dynamic prompt generation for recipe formatting."""
import logging

logger = logging.getLogger(__name__)


class PromptBuilder:
    """Builds recipe formatting prompts with dynamic schema injection."""

    def __init__(self, notion_service):
        """Initialize prompt builder.

        Args:
            notion_service: NotionSchemaService instance
        """
        self.notion_service = notion_service

    def build_recipe_prompt(self, file_refs: str) -> str:
        """Build complete recipe formatting prompt.

        Args:
            file_refs: File reference string for images/URLs

        Returns:
            Complete prompt text
        """
        logger.debug("Building recipe prompt...")
        logger.debug("Fetching Notion schema...")
        schema = self.notion_service.get_schema()
        logger.debug(f"Schema fetched: {len(schema.get('tags', []))} tags available")
        tags_list = ', '.join(schema['tags'])
        cuisines_list = ', '.join(schema['cuisines'])

        return f"""Read the recipe from the file(s) below and format it.

**Formatting rules:**

Servings:
- ALWAYS standardize to 4 servings
- Scale all ingredient quantities to 4 servings
- If servings not specified, estimate original serving size then scale to 4

Ingredients:
- Convert to metric (grams for solids, ml for liquids)
- Keep whole items as-is (e.g., "1 red bell pepper")
- Use grams for: sugars, spices, flour, butter, nuts, cheese, tofu/paneer
- Use ml for: oils, sauces, liquids
- Format as todo list: `- [ ] 200g chicken breast`

Instructions:
- Condense verbose steps into concise actions
- Use format: "Action: Brief description, timing."

Output format:
## Ingredients
- [ ] [metric measurement] ingredient

## Instructions
1. **Brief title:** Concise action with timing.

**File(s) to read:**
{file_refs}

**After formatting, upload to Notion:**
1. Use mcp__claude_ai_Notion__notion-create-pages tool
2. Data source: {self.notion_service.datasource_id}
3. Set these properties in the tool call:

EXAMPLE tool call structure:
{{
  "icon": {{"type": "emoji", "emoji": "🍛"}},
  "properties": {{
    "Name": {{"title": [{{"text": {{"content": "Butter Chicken"}}}}]}},
    "Servings": {{"number": 4}},
    "Tags": {{"multi_select": [{{"name": "Chicken"}}, {{"name": "Curry"}}]}},
    "Cuisine": {{"select": {{"name": "Indian"}}}}
  }},
  "content": "<formatted recipe markdown>"
}}

Property instructions:
- icon: MUST be separate from Name. Structure: {{"type": "emoji", "emoji": "🍛"}}
- Name: Plain text only (NO emoji). Example: "Butter Chicken" NOT "🍛 Butter Chicken"
- Servings: Always 4
- Tags: Multi-select array. Available tags: {tags_list}
  Tag selection rules:
  * "Vegetarian": no meat/fish
  * "Vegan": no animal products
  * "Quick": under 30 minutes
  * "Curry": curry-based dish
  * "Comfort Food": rich, hearty, indulgent
  * "Healthy": light, nutritious, low-fat
  * Protein tags: "Chicken", "Beef", "Pork", "Lamb", "Fish", "Seafood", "Tofu", "Eggs"
  * SKIP Tags property entirely if no matches (don't guess)
- Cuisine: Single select. Options: {cuisines_list}
4. Content: formatted recipe in Notion Markdown

Return the Notion page URL at the end."""
