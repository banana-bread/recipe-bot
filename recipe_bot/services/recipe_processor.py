"""Recipe processing orchestration with parallel Claude subagents."""
import asyncio
import logging

logger = logging.getLogger(__name__)


class RecipeProcessor:
    """Orchestrates recipe processing from photos/URLs to Notion."""

    def __init__(self, claude_service, prompt_builder, file_manager, notion_service):
        self.claude_service = claude_service
        self.prompt_builder = prompt_builder
        self.file_manager = file_manager
        self.notion_service = notion_service

    async def process_photos(self, photos, context) -> dict:
        """Process recipe photos and return result."""
        logger.debug(f"Entered process_photos with {len(photos)} photos")
        temp_dir = None
        try:
            photo_paths = await self.file_manager.download_photos(photos, context)
            logger.debug(f"Downloaded {len(photo_paths)} photos to {photo_paths[0].parent}")
            temp_dir = photo_paths[0].parent

            file_refs = '\n'.join(f'- {p}' for p in photo_paths)
            return await self._process(file_refs)

        except asyncio.TimeoutError:
            logger.error("Processing timed out")
            return {'success': False, 'error_type': 'timeout', 'message': 'Processing timed out'}
        except FileNotFoundError:
            logger.error("Claude CLI not found")
            return {'success': False, 'error_type': 'cli_missing', 'message': 'Claude CLI not installed'}
        except Exception as e:
            logger.exception("Unexpected error")
            return {'success': False, 'error_type': 'unexpected', 'message': str(e)[:300]}
        finally:
            if temp_dir:
                self.file_manager.cleanup_temp_dir(temp_dir)

    async def process_url(self, url: str) -> dict:
        """Process recipe URL and return result."""
        try:
            file_refs = f'- URL: {url}'
            return await self._process(file_refs)

        except Exception as e:
            logger.exception("Error processing URL")
            return {'success': False, 'error_type': 'unexpected', 'message': str(e)[:300]}

    async def _process(self, file_refs: str) -> dict:
        """Run 4 parallel Claude calls, assemble recipe, create Notion page."""
        pb = self.prompt_builder

        ingredients_p = pb.build_ingredients_prompt(file_refs)
        instructions_p = pb.build_instructions_prompt(file_refs)
        tags_p = pb.build_tags_prompt(file_refs)
        metadata_p = pb.build_metadata_prompt(file_refs)

        logger.info("Running 4 parallel Claude subagents...")
        ingredients_r, instructions_r, tags_r, metadata_r = await asyncio.gather(
            self.claude_service.run_prompt(ingredients_p),
            self.claude_service.run_prompt(instructions_p),
            self.claude_service.run_prompt(tags_p),
            self.claude_service.run_prompt(metadata_p),
        )

        recipe = {
            'name': metadata_r['name'],
            'emoji': metadata_r['emoji'],
            'cuisine': metadata_r['cuisine'],
            'servings': ingredients_r['servings'],
            'ingredients': ingredients_r['ingredients'],
            'instructions': instructions_r['instructions'],
            'tags': tags_r['tags'],
        }

        logger.info(f"Recipe assembled: {recipe['name']} ({recipe['servings']} servings)")

        notion_url = await self.notion_service.create_recipe_page(recipe)
        return {'success': True, 'notion_url': notion_url}
