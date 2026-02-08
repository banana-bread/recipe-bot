"""File management for temporary photo storage."""
import logging
import tempfile
from pathlib import Path

logger = logging.getLogger(__name__)


class FileManager:
    """Manages temporary file storage and cleanup for recipe photos."""

    def __init__(self):
        """Initialize file manager."""
        # No initialization needed currently

    async def download_photos(self, photos, context) -> list[Path]:
        """Download photos to temporary directory.

        Args:
            photos: List of Telegram photo objects
            context: Telegram bot context

        Returns:
            List of paths to downloaded files
        """
        temp_dir = Path(tempfile.mkdtemp())
        logger.info(f"Created temp directory: {temp_dir}")

        photo_paths = []
        for idx, photo_file_obj in enumerate(photos):
            photo_path = temp_dir / f'recipe_{idx}.jpg'
            await photo_file_obj.download_to_drive(str(photo_path))
            photo_paths.append(photo_path)
            logger.info(f"Downloaded photo {idx}")

        return photo_paths

    def cleanup_temp_dir(self, temp_dir: Path):
        """Clean up temporary directory and its contents.

        Args:
            temp_dir: Path to temporary directory
        """
        try:
            for file in temp_dir.glob('*'):
                file.unlink()
            temp_dir.rmdir()
            logger.debug(f"Cleaned up {temp_dir}")
        except Exception as e:
            logger.warning(f"Cleanup failed: {e}")
