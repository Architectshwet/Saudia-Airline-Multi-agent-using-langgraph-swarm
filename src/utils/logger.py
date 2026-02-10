import logging
import sys


def get_logger(name: str, level: int | None = None) -> logging.Logger:
    """Get a configured logger instance.

    Args:
        name: The name of the logger (usually __name__)
        level: Optional logging level (defaults to INFO)

    Returns:
        A configured logger instance
    """
    logger = logging.getLogger(name)

    # Only configure if not already configured
    if not logger.handlers:
        if level is None:
            level = logging.INFO

        logger.setLevel(level)

        # Console handler
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(level)

        # Formatter
        formatter = logging.Formatter(
            "%(asctime)s - %(name)s - %(levelname)s - %(message)s", datefmt="%Y-%m-%d %H:%M:%S"
        )
        console_handler.setFormatter(formatter)

        logger.addHandler(console_handler)

    return logger
