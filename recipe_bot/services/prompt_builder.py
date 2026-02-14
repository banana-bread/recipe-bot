"""Dynamic prompt generation for recipe formatting."""
import logging

from ..config import NOTION_TAGS, NOTION_CUISINES

logger = logging.getLogger(__name__)

JSON_SUFFIX = '\n\nReturn ONLY valid JSON, no markdown, no explanation.'


class PromptBuilder:
    """Builds focused prompts for parallel recipe processing."""

    def build_ingredients_prompt(self, file_refs: str) -> str:
        return f"""Read the recipe from the file(s) below and extract the ingredients.

**File(s):** {file_refs}

**Rules:**
- Convert solids to grams, liquids to ml. Keep whole items as-is (e.g. "1 red bell pepper")
- Keep the original serving size as-is (do NOT scale)
- Each ingredient as a concise string: "200g chicken breast"

Return JSON: {{"servings": <number>, "ingredients": ["200g chicken breast", "400ml coconut milk", ...]}}{JSON_SUFFIX}"""

    def build_instructions_prompt(self, file_refs: str) -> str:
        return f"""Read the recipe from the file(s) below and extract the instructions.

**File(s):** {file_refs}

**Rules:**
- Condense each step: "**Brief title:** Concise action with timing."
- Keep the logical order

Return JSON: {{"instructions": ["**Sear chicken:** Cook 3 min per side until golden.", ...]}}{JSON_SUFFIX}"""

    def build_tags_prompt(self, file_refs: str) -> str:
        tags_list = ', '.join(NOTION_TAGS)
        return f"""Read the recipe from the file(s) below and select appropriate tags.

**File(s):** {file_refs}

**Available tags:** {tags_list}

**Rules:**
- Vegetarian=no meat/fish, Vegan=no animal products, Quick=under 30min
- Curry=curry-based, Comfort Food=rich/hearty, Healthy=light/nutritious
- Protein: Chicken, Beef, Pork, Lamb, Fish, Seafood, Tofu, Eggs
- Only include tags that clearly apply. Empty list if none match.

Return JSON: {{"tags": ["Chicken", "Curry"]}}{JSON_SUFFIX}"""

    def build_metadata_prompt(self, file_refs: str) -> str:
        cuisines_list = ', '.join(NOTION_CUISINES)
        return f"""Read the recipe from the file(s) below and extract metadata.

**File(s):** {file_refs}

**Rules:**
- name: Plain text recipe name, NO emoji
- emoji: Single emoji that represents the dish
- cuisine: One of [{cuisines_list}]

Return JSON: {{"name": "Butter Chicken", "emoji": "🍛", "cuisine": "Indian"}}{JSON_SUFFIX}"""
