"""
Enterprise logging configuration.

Provides:
- Console logging (human-readable, colorized-friendly format)
- Rotating file logging (persisted under LOG_DIR)
- A `get_logger(name)` factory for consistent logger usage across the app
- A JSON-ish structured formatter for machine-parseable log lines

This module is intentionally dependency-light (stdlib `logging` only) so it
has zero risk of import cycles with the rest of the application.
"""
import logging
import logging.handlers
import os
import sys
from datetime import datetime, timezone
from typing import Any, Dict

from app.config.settings import get_settings

settings = get_settings()

_CONFIGURED = False


class StructuredFormatter(logging.Formatter):
    """Formats log records as structured key=value lines for easy parsing."""

    def format(self, record: logging.LogRecord) -> str:
        payload: Dict[str, Any] = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        correlation_id = getattr(record, "correlation_id", None)
        if correlation_id:
            payload["correlation_id"] = correlation_id
        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)

        return " ".join(f'{key}="{value}"' for key, value in payload.items())


def configure_logging() -> None:
    """Configure root logging handlers exactly once per process."""
    global _CONFIGURED
    if _CONFIGURED:
        return

    os.makedirs(settings.LOG_DIR, exist_ok=True)
    log_level = getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO)

    root_logger = logging.getLogger()
    root_logger.setLevel(log_level)
    root_logger.handlers.clear()

    formatter = StructuredFormatter()

    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(formatter)
    root_logger.addHandler(console_handler)

    file_handler = logging.handlers.RotatingFileHandler(
        filename=os.path.join(settings.LOG_DIR, "sentinelai.log"),
        maxBytes=10 * 1024 * 1024,  # 10 MB
        backupCount=5,
        encoding="utf-8",
    )
    file_handler.setFormatter(formatter)
    root_logger.addHandler(file_handler)

    error_file_handler = logging.handlers.RotatingFileHandler(
        filename=os.path.join(settings.LOG_DIR, "sentinelai-error.log"),
        maxBytes=10 * 1024 * 1024,
        backupCount=5,
        encoding="utf-8",
    )
    error_file_handler.setLevel(logging.ERROR)
    error_file_handler.setFormatter(formatter)
    root_logger.addHandler(error_file_handler)

    _CONFIGURED = True


def get_logger(name: str) -> logging.Logger:
    """Return a named logger, ensuring global logging config has run."""
    configure_logging()
    return logging.getLogger(name)
