# utils/logger.py
import logging

logger = logging.getLogger('telegram_osint')
logger.setLevel(logging.INFO)
handler = logging.FileHandler('scraper.log')
handler.setFormatter(logging.Formatter('%(asctime)s - %(levelname)s - %(message)s'))
logger.addHandler(handler)

__all__ = ['logger']  # Explicitly exports the logger