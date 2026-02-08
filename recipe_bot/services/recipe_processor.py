"""Recipe processing orchestration."""
import logging
import subprocess
from pathlib import Path

from ..utils.url_extractor import extract_notion_url

logger = logging.getLogger(__name__)


class RecipeProcessor:
    """Orchestrates recipe processing from photos/URLs to Notion."""

    def __init__(self, claude_service, prompt_builder, file_manager):
        """Initialize recipe processor.

        Args:
            claude_service: ClaudeService instance
            prompt_builder: PromptBuilder instance
            file_manager: FileManager instance
        """
        self.claude_service = claude_service
        self.prompt_builder = prompt_builder
        self.file_manager = file_manager

    async def process_photos(self, photos, context) -> dict:
        """Process recipe photos and return result.

        Args:
            photos: List of Telegram photo objects
            context: Telegram bot context

        Returns:
            Result dict with success/error info
        """
        logger.debug(f"Entered process_photos with {len(photos)} photos")
        temp_dir = None
        try:
            # Download photos
            photo_paths = await self.file_manager.download_photos(photos, context)
            logger.debug(f"Downloaded {len(photo_paths)} photos to {photo_paths[0].parent}")
            temp_dir = photo_paths[0].parent

            # Build prompt
            file_refs = '\n'.join(f'- {p}' for p in photo_paths)
            prompt = self.prompt_builder.build_recipe_prompt(file_refs)
            logger.debug(f"Built prompt ({len(prompt)} chars)")

            # Run Claude
            logger.info(f"Starting recipe processing for {len(photo_paths)} photo(s)...")
            logger.debug("Calling claude_service.run_prompt()...")
            result = self.claude_service.run_prompt(prompt)
            logger.debug(f"run_prompt() returned with exit code {result.returncode}")

            # Extract URL
            output = result.stdout + result.stderr
            notion_url = extract_notion_url(output)

            if notion_url:
                return {'success': True, 'notion_url': notion_url}
            elif result.returncode != 0:
                return {
                    'success': False,
                    'error_type': 'processing',
                    'message': 'Claude returned an error'
                }
            else:
                return {
                    'success': False,
                    'error_type': 'no_url',
                    'message': 'No Notion URL found in output'
                }

        except subprocess.TimeoutExpired:
            logger.error("Processing timed out")
            return {
                'success': False,
                'error_type': 'timeout',
                'message': 'Processing timed out'
            }
        except FileNotFoundError:
            logger.error("Claude CLI not found")
            return {
                'success': False,
                'error_type': 'cli_missing',
                'message': 'Claude CLI not installed'
            }
        except Exception as e:
            logger.exception("Unexpected error")
            return {
                'success': False,
                'error_type': 'unexpected',
                'message': str(e)[:300]
            }
        finally:
            if temp_dir:
                self.file_manager.cleanup_temp_dir(temp_dir)

    async def process_url(self, url: str) -> dict:
        """Process recipe URL and return result.

        Args:
            url: Recipe URL

        Returns:
            Result dict with success/error info
        """
        try:
            file_refs = f'- URL: {url}'
            prompt = self.prompt_builder.build_recipe_prompt(file_refs)

            logger.info(f"Processing URL: {url}")
            result = self.claude_service.run_prompt(prompt)

            output = result.stdout + result.stderr
            notion_url = extract_notion_url(output)

            if notion_url:
                return {'success': True, 'notion_url': notion_url}
            else:
                return {
                    'success': False,
                    'error_type': 'processing',
                    'message': 'Failed to process URL'
                }

        except Exception as e:
            logger.exception("Error processing URL")
            return {
                'success': False,
                'error_type': 'unexpected',
                'message': str(e)[:300]
            }
