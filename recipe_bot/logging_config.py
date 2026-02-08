"""Logging configuration for the recipe bot."""
import logging
from .config import LOG_FILE, LOG_LEVEL


def setup_logging():
    """Configure file and console handlers for application logging."""
    import sys

    logging.basicConfig(
        level=LOG_LEVEL,
        format='%(asctime)s [%(levelname)s] %(message)s',
        handlers=[
            logging.FileHandler(LOG_FILE),
            logging.StreamHandler(sys.stdout)
        ]
    )
