"""
Centralized logging configuration.

Call `configure_logging()` once at app startup. All modules then use
`logging.getLogger(__name__)` and inherit the configured handlers.
"""

import logging
import sys
from typing import Final

from app.config import get_settings


_LOG_FORMAT: Final[str] = (
    "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
)
_DATE_FORMAT: Final[str] = "%Y-%m-%d %H:%M:%S"


def configure_logging() -> None:
    """
    Configure the root logger.

    In development: human-readable output to stdout.
    In production: also human-readable (swap for JSON formatter later).
    """
    settings = get_settings()
    level = logging.DEBUG if settings.DEBUG else logging.INFO

    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(logging.Formatter(fmt=_LOG_FORMAT, datefmt=_DATE_FORMAT))

    root = logging.getLogger()
    root.handlers.clear()  # avoid duplicate handlers on reload
    root.setLevel(level)
    root.addHandler(handler)

    # Tame noisy third-party loggers
    logging.getLogger("uvicorn.access").setLevel(logging.WARNING)
    logging.getLogger("sqlalchemy.engine").setLevel(
        logging.INFO if settings.DATABASE_ECHO else logging.WARNING
    )


def get_logger(name: str) -> logging.Logger:
    """Return a logger for the given module name."""
    return logging.getLogger(name)