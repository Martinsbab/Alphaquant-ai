"""
AlphaQuant AI - Structured JSON Logging Framework

Configures production-grade JSON structured logging with correlation IDs, timestamps,
caller context, and log level filtering.
"""

from __future__ import annotations

from datetime import datetime, timezone
import json
import logging
import sys
from typing import Any, Dict


class JSONFormatter(logging.Formatter):
    """
    Formats log records as structured JSON strings.
    """

    def format(self, record: logging.LogRecord) -> str:
        log_entry: Dict[str, Any] = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "module": record.module,
            "filename": record.filename,
            "line_no": record.lineno,
        }

        if hasattr(record, "correlation_id"):
            log_entry["correlation_id"] = getattr(record, "correlation_id")

        if record.exc_info:
            log_entry["exception"] = self.formatException(record.exc_info)

        return json.dumps(log_entry)


def setup_logging(log_level: str = "INFO", log_format: str = "json") -> None:
    """
    Configures root logger handlers and formatters.
    """
    root_logger = logging.getLogger()
    root_logger.setLevel(getattr(logging, log_level.upper(), logging.INFO))

    # Clear existing handlers
    for handler in root_logger.handlers[:]:
        root_logger.removeHandler(handler)

    console_handler = logging.StreamHandler(sys.stdout)

    if log_format.lower() == "json":
        console_handler.setFormatter(JSONFormatter())
    else:
        standard_fmt = "[%(asctime)s] [%(levelname)s] [%(name)s]: %(message)s"
        console_handler.setFormatter(logging.Formatter(standard_fmt))

    root_logger.addHandler(console_handler)
