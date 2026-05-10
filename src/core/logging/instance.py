import logging
import sys
from src._config.config import get_settings

# Use a standard logger named after the package/module
logger = logging.getLogger("b2b_rag")

def setup_logging():
    """
    Configures the root logger based on centralized settings.
    This should be called early in the application lifecycle.
    """
    settings = get_settings()
    
    # Map string level to logging constant
    level = getattr(logging, settings.log_level.upper(), logging.INFO)
    
    # Configure root logger
    logging.basicConfig(
        level=level,
        format=settings.log_format,
        handlers=[
            logging.StreamHandler(sys.stdout)
        ],
        force=True, 
    )
    
    # Ensure our named logger also has the correct level
    logger.setLevel(level)