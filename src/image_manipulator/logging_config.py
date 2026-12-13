"""Logging configuration for the application."""

import logging
import sys
from logging.handlers import RotatingFileHandler
from typing import Optional

LOG_MAX_BYTES = 1_000_000
LOG_BACKUP_COUNT = 1


def setup_logging(level: int = logging.INFO, log_file: Optional[str] = None) -> None:
    """Configure application logging.

    A windowed PyInstaller build has no stdout, so the file handler is the
    only place the log survives. It is rotated to keep it small.

    Args:
        level: Logging level (default: INFO).
        log_file: Optional log file path.
    """
    handlers = []
    if sys.stdout is not None:
        handlers.append(logging.StreamHandler(sys.stdout))
    if log_file:
        handlers.append(
            RotatingFileHandler(
                log_file,
                maxBytes=LOG_MAX_BYTES,
                backupCount=LOG_BACKUP_COUNT,
                encoding="utf-8",
            )
        )
    if not handlers:
        handlers.append(logging.NullHandler())

    logging.basicConfig(
        level=level,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        handlers=handlers,
    )

    # Suppress noisy third-party loggers
    logging.getLogger("PIL").setLevel(logging.WARNING)
    logging.getLogger("tkinterdnd2").setLevel(logging.WARNING)


def get_logger(name: str) -> logging.Logger:
    """Get a logger for a module."""
    return logging.getLogger(name)
