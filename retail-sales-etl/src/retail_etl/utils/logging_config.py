import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path


def setup_logger(
    project_root: Path,
    log_directory: str = "logs",
    logger_name: str = "retail_etl",
) -> logging.Logger:
    """
    Configure centralized application logging.

    Logs are written to both:
    1. Console
    2. A rotating log file
    """

    log_path = project_root / log_directory
    log_path.mkdir(parents=True, exist_ok=True)

    logger = logging.getLogger(logger_name)
    logger.setLevel(logging.INFO)

    # Prevent duplicate handlers when the logger is reused.
    if logger.handlers:
        return logger

    formatter = logging.Formatter(
        fmt=("%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"),
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    # Console logging.
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(formatter)

    # Rotating file logging.
    file_handler = RotatingFileHandler(
        log_path / "retail_etl.log",
        maxBytes=5 * 1024 * 1024,
        backupCount=5,
        encoding="utf-8",
    )

    file_handler.setLevel(logging.INFO)
    file_handler.setFormatter(formatter)

    logger.addHandler(console_handler)
    logger.addHandler(file_handler)

    return logger
