import logging
from src._config.config import get_settings
import os
# change current for testing pupose it will be changed back in production
logger = logging.Logger(__name__, logging.INFO)
def setup_logging():
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
        force=True, 
    )