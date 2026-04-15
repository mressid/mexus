import logging
from src.config import get_settings
import os
logger = logging.Logger("global-logger", os.environ.get("LOGGING_LEVEL") if os.environ.get("LOGGING_LEVEL") is not None else "INFO")