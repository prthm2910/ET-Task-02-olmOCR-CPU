import logging
import sys

def setup_logger(level=logging.DEBUG):
    """
    Sets up the root logger with a detailed console format.
    """
    # Create root logger
    logger = logging.getLogger()
    logger.setLevel(level)

    # Suppress noisy PIL/Pillow debug logging
    logging.getLogger("PIL").setLevel(logging.WARNING)

    # Prevent duplicate handlers if called multiple times
    if not logger.handlers:
        # Create console handler with detailed format
        console_handler = logging.StreamHandler(sys.stdout)
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        console_handler.setFormatter(formatter)
        logger.addHandler(console_handler)

    return logger
