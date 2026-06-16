"""Structured logging configuration for the application.

Uses Python's built-in logging with structured JSON-like formatting for
production readiness and easy log aggregation.
"""

import logging
import sys
from datetime import datetime, timezone


class StructuredFormatter(logging.Formatter):
    """Custom log formatter that outputs structured log entries."""

    def format(self, record: logging.LogRecord) -> str:
        timestamp = datetime.now(timezone.utc).isoformat()
        level = record.levelname
        logger_name = record.name
        message = record.getMessage()
        location = f"{record.filename}:{record.lineno}"

        log_entry = f"{timestamp} | {level:<8} | {logger_name} | {location} | {message}"

        if record.exc_info:
            log_entry += f"\n{self.formatException(record.exc_info)}"

        return log_entry


def get_logger(name: str) -> logging.Logger:
    """Create and return a configured logger instance.

    Args:
        name: The name for the logger, typically __name__ of the calling module.

    Returns:
        A configured logging.Logger instance.
    """
    logger = logging.getLogger(name)

    if not logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        handler.setFormatter(StructuredFormatter())
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)
        logger.propagate = False

    return logger
