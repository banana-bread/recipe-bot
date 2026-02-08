"""Photo batching with timer-based grouping."""
from collections import defaultdict


class BatchManager:
    """Manages photo batching with configured timer for grouping multiple photos."""

    def __init__(self, delay: int):
        """Initialize batch manager.

        Args:
            delay: Delay in seconds for batching photos
        """
        self.delay = delay
        self.batches = defaultdict(lambda: {'photos': [], 'timer': None})

    def add_photo(self, chat_id: int, photo):
        """Add photo to batch and reset timer.

        Args:
            chat_id: Telegram chat ID
            photo: Photo object to add

        Returns:
            Batch dict with photos and timer
        """
        batch = self.batches[chat_id]
        batch['photos'].append(photo)

        # Cancel existing timer
        if batch['timer']:
            batch['timer'].cancel()

        return batch

    def get_batch(self, chat_id: int) -> list:
        """Get and clear batch for chat.

        Args:
            chat_id: Telegram chat ID

        Returns:
            List of photos in batch
        """
        photos = self.batches[chat_id]['photos']
        self.batches[chat_id] = {'photos': [], 'timer': None}
        return photos

    def cancel_timer(self, chat_id: int):
        """Cancel timer for chat.

        Args:
            chat_id: Telegram chat ID
        """
        if self.batches[chat_id]['timer']:
            self.batches[chat_id]['timer'].cancel()
