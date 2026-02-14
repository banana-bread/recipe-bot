"""Notion API service for creating recipe pages."""
import logging
from notion_client import AsyncClient

logger = logging.getLogger(__name__)


class NotionService:
    """Service for creating recipe pages in Notion via direct API."""

    def __init__(self, token: str, database_id: str):
        self.client = AsyncClient(auth=token)
        self.database_id = database_id

    async def create_recipe_page(self, recipe: dict) -> str:
        """Create a recipe page in Notion and return its URL.

        Args:
            recipe: Dict with keys: name, emoji, servings, tags, cuisine,
                    ingredients, instructions

        Returns:
            Notion page URL
        """
        properties = {
            'Name': {'title': [{'text': {'content': recipe['name']}}]},
            'Servings': {'number': recipe['servings']},
        }

        if recipe.get('tags'):
            properties['Tags'] = {
                'multi_select': [{'name': t} for t in recipe['tags']]
            }

        if recipe.get('cuisine'):
            properties['Cuisine'] = {'select': {'name': recipe['cuisine']}}

        children = self._build_blocks(
            recipe['ingredients'], recipe['instructions']
        )

        page = await self.client.pages.create(
            parent={'database_id': self.database_id},
            icon={'type': 'emoji', 'emoji': recipe['emoji']},
            properties=properties,
            children=children,
        )

        url = page['url']
        logger.info(f"Created Notion page: {url}")
        return url

    def _build_blocks(self, ingredients: list, instructions: list) -> list:
        """Build Notion block children for recipe content."""
        blocks = [
            {
                'object': 'block',
                'type': 'heading_2',
                'heading_2': {
                    'rich_text': [{'type': 'text', 'text': {'content': 'Ingredients'}}]
                },
            },
        ]

        for item in ingredients:
            blocks.append({
                'object': 'block',
                'type': 'to_do',
                'to_do': {
                    'rich_text': [{'type': 'text', 'text': {'content': item}}],
                    'checked': False,
                },
            })

        blocks.append({
            'object': 'block',
            'type': 'heading_2',
            'heading_2': {
                'rich_text': [{'type': 'text', 'text': {'content': 'Instructions'}}]
            },
        })

        for step in instructions:
            blocks.append({
                'object': 'block',
                'type': 'numbered_list_item',
                'numbered_list_item': {
                    'rich_text': [{'type': 'text', 'text': {'content': step}}],
                },
            })

        return blocks
