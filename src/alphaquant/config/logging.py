"""
AlphaQuant AI - Logging Configuration

Structured logging setup using Loguru with JSON formatting,
context enrichment, and multiple output sinks.
"""

from __future__ import annotations

import sys
import json
import logging
from pathlib import Path
from typing import Any, Callable, Optional
from functools import lru_cache

from loguru import logger
from loguru._defaults import LOGURU_FORMAT
from pydantic import BaseModel, Field

from alphaquant.config.settings import get_settings, LoggingSettings


# --- Custom Log Levels ---

TRACE_LEVEL = 5
DEBUG_LEVEL = 10
INFO_LEVEL = 20
SUCCESS_LEVEL = 25
WARNING_LEVEL = 30
ERROR_LEVEL = 40
CRITICAL_LEVEL = 50

# Add custom levels if not present
if not hasattr(logger, "trace"):
    logger.level("TRACE", no=TRACE_LEVEL, color="<cyan>", icon="🔍")
if not hasattr(logger, "success"):
    logger.level("SUCCESS", no=SUCCESS_LEVEL, color="<green>", icon="✅")


# --- Formatters ---

class JSONFormatter:
    """JSON formatter for structured logging."""

    def __init__(self, include_extra: bool = True, include_context: bool = True):
        self.include_extra = include_extra
        self.include_context = include_context

    def format(self, record: "loguru.Record") -> str:
        """Format log record as JSON."""
        log_data = {
            "timestamp": record["time"].isoformat(),
            "level": record["level"].name,
            "logger": record["name"],
            "module": record["module"],
            "function": record["function"],
            "line": record["line"],
            "message": record["message"],
            "thread_id": record["thread"].id,
            "process_id": record["process"].id,
        }

        # Add extra fields
        if self.include_extra and record["extra"]:
            log_data.update(record["extra"])

        # Add context if available
        if self.include_context and "context" in record["extra"]:
            log_data["context"] = record["extra"]["context"]

        # Add exception info
        if record["exception"]:
            log_data["exception"] = {
                "type": record["exception"].type.__name__,
                "message": str(record["exception"].value),
                "traceback": record["exception"].traceback,
            }

        return json.dumps(log_data, default=str, ensure_ascii=False)


class ConsoleFormatter:
    """Human-readable console formatter with colors."""

    def __init__(self, colorize: bool = True):
        self.colorize = colorize

    def format(self, record: "loguru.Record") -> str:
        """Format log record for console output."""
        time_str = record["time"].strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]
        level_str = f"<level>{record['level'].name: <8}</level>" if self.colorize else f"{record['level'].name: <8}"
        name_str = f"<cyan>{record['name']}</cyan>" if self.colorize else record["name"]
        func_str = f"<blue>{record['function']}</blue>" if self.colorize else record["function"]
        line_str = f"<yellow>{record['line']}</yellow>" if self.colorize else str(record["line"])

        # Format extra fields
        extra_str = ""
        if record["extra"]:
            extra_items = []
            for k, v in record["extra"].items():
                if k not in ("context",):
                    extra_items.append(f"{k}={v!r}")
            if extra_items:
                extra_str = " " + " ".join(extra_items)

        return (
            f"<green>{time_str}</green> | "
            f"{level_str} | "
            f"{name_str}:{func_str}:{line_str} - "
            f"<level>{record['message']}</level>"
            f"{extra_str}"
        )


# --- Context Management ---

class LogContext:
    """Context manager for adding structured context to logs."""

    def __init__(self, **context: Any):
        self.context = context
        self._token: Optional[int] = None

    def __enter__(self) -> LogContext:
        self._token = logger.add(self._filter, filter=self._filter_func)
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        if self._token is not None:
            logger.remove(self._token)

    def _filter_func(self, record: "loguru.Record") -> bool:
        record["extra"].update(self.context)
        return True

    def _filter(self, message: str) -> str:
        return message


def bind_context(**context: Any) -> Callable[["loguru.Record"], bool]:
    """Create a filter function that binds context to log records."""
    def _filter(record: "loguru.Record") -> bool:
        record["extra"].update(context)
        return True
    return _filter


def contextualize(**context: Any) -> LogContext:
    """Create a context manager for structured logging context."""
    return LogContext(**context)


# --- Sink Configuration ---

def configure_sinks(settings: LoggingSettings) -> list[dict[str, Any]]:
    """Configure log sinks based on settings."""
    sinks = []

    # Console sink
    if settings.console_enabled:
        console_format = ConsoleFormatter(colorize=settings.console_colorize).format
        sinks.append({
            "sink": sys.stdout,
            "format": console_format,
            "level": settings.level,
            "colorize": settings.console_colorize,
            "backtrace": settings.backtrace,
            "diagnose": settings.diagnose,
        })

    # File sink (JSON)
    if settings.file_enabled:
        file_path = Path(settings.file_path)
        file_path.parent.mkdir(parents=True, exist_ok=True)
        sinks.append({
            "sink": str(file_path),
            "format": JSONFormatter().format,
            "level": settings.level,
            "rotation": settings.file_rotation,
            "retention": settings.file_retention,
            "compression": settings.file_compression,
            "enqueue": settings.file_enqueue,
            "serialize": False,  # We handle serialization in formatter
        })

    # Error file sink
    if settings.error_file_enabled:
        error_path = Path(settings.error_file_path)
        error_path.parent.mkdir(parents=True, exist_ok=True)
        sinks.append({
            "sink": str(error_path),
            "format": JSONFormatter().format,
            "level": "ERROR",
            "rotation": settings.file_rotation,
            "retention": settings.file_retention,
            "compression": settings.file_compression,
            "enqueue": settings.file_enqueue,
        })

    # Syslog sink (optional)
    if settings.syslog_enabled:
        sinks.append({
            "sink": f"syslog://{settings.syslog_host}:{settings.syslog_port}",
            "format": JSONFormatter().format,
            "level": settings.level,
        })

    return sinks


# --- Intercept Standard Logging ---

class InterceptHandler(logging.Handler):
    """Intercept standard logging and redirect to Loguru."""

    def emit(self, record: logging.LogRecord) -> None:
        # Get corresponding Loguru level
        try:
            level = logger.level(record.levelname).name
        except ValueError:
            level = record.levelno

        # Find caller from where the logged message originated
        frame, depth = logging.currentframe(), 2
        while frame.f_code.co_filename == logging.__file__:
            frame = frame.f_back
            depth += 1

        logger.opt(depth=depth, exception=record.exc_info).log(level, record.getMessage())


def setup_stdlib_logging() -> None:
    """Redirect standard library logging to Loguru."""
    logging.basicConfig(handlers=[InterceptHandler()], level=0, force=True)

    # Disable uvicorn access logs if needed
    for logger_name in ("uvicorn.access", "uvicorn.error", "fastapi"):
        logging_logger = logging.getLogger(logger_name)
        logging_logger.handlers = [InterceptHandler()]
        logging_logger.propagate = False


# --- Main Configuration ---

@lru_cache(maxsize=1)
def configure_logging(settings: Optional[LoggingSettings] = None) -> None:
    """
    Configure Loguru logging with the given settings.

    This function is idempotent - calling it multiple times will
    reconfigure logging each time.
    """
    if settings is None:
        settings = get_settings().logging

    # Remove all existing sinks
    logger.remove()

    # Configure new sinks
    sinks = configure_sinks(settings)
    for sink_config in sinks:
        logger.add(**sink_config)

    # Set up stdlib logging interception
    if settings.intercept_stdlib:
        setup_stdlib_logging()

    # Log configuration
    logger.info(
        "Logging configured",
        level=settings.level,
        format=settings.format,
        console_enabled=settings.console_enabled,
        file_enabled=settings.file_enabled,
        file_path=settings.file_path if settings.file_enabled else None,
    )


def get_logger(name: Optional[str] = None) -> "loguru.Logger":
    """
    Get a logger instance with optional name binding.

    Args:
        name: Logger name (typically __name__)

    Returns:
        Configured logger instance
    """
    if name:
        return logger.bind(logger=name)
    return logger


# --- Structured Logging Helpers ---

def log_function_call(
    func_name: str,
    args: tuple = (),
    kwargs: Optional[dict] = None,
    level: str = "DEBUG",
) -> None:
    """Log a function call with arguments."""
    logger.log(
        level,
        f"Calling {func_name}",
        function=func_name,
        args=args,
        kwargs=kwargs or {},
    )


def log_function_result(
    func_name: str,
    result: Any,
    duration_ms: float,
    level: str = "DEBUG",
) -> None:
    """Log a function result with duration."""
    logger.log(
        level,
        f"Completed {func_name} in {duration_ms:.2f}ms",
        function=func_name,
        duration_ms=duration_ms,
        result_type=type(result).__name__,
    )


def log_exception(
    exc: Exception,
    context: Optional[dict] = None,
    level: str = "ERROR",
) -> None:
    """Log an exception with context."""
    logger.log(
        level,
        f"Exception: {type(exc).__name__}: {exc}",
        exception_type=type(exc).__name__,
        exception_message=str(exc),
        context=context or {},
        exc_info=exc,
    )


def log_performance(
    operation: str,
    duration_ms: float,
    metadata: Optional[dict] = None,
    level: str = "INFO",
) -> None:
    """Log a performance metric."""
    logger.log(
        level,
        f"Performance: {operation} took {duration_ms:.2f}ms",
        operation=operation,
        duration_ms=duration_ms,
        metadata=metadata or {},
    )


def log_business_event(
    event: str,
    entity_type: str,
    entity_id: str,
    metadata: Optional[dict] = None,
    level: str = "INFO",
) -> None:
    """Log a business event for audit trail."""
    logger.log(
        level,
        f"Business event: {event}",
        event=event,
        entity_type=entity_type,
        entity_id=entity_id,
        metadata=metadata or {},
        event_type="business",
    )


# --- Decorators ---

def log_calls(level: str = "DEBUG", include_args: bool = True, include_result: bool = True):
    """Decorator to log function calls."""
    def decorator(func: Callable) -> Callable:
        import functools
        import time

        @functools.wraps(func)
        def sync_wrapper(*args, **kwargs):
            start = time.perf_counter()
            if include_args:
                log_function_call(func.__name__, args, kwargs, level)
            try:
                result = func(*args, **kwargs)
                duration = (time.perf_counter() - start) * 1000
                if include_result:
                    log_function_result(func.__name__, result, duration, level)
                return result
            except Exception as e:
                duration = (time.perf_counter() - start) * 1000
                log_exception(e, {"function": func.__name__, "duration_ms": duration}, "ERROR")
                raise

        @functools.wraps(func)
        async def async_wrapper(*args, **kwargs):
            start = time.perf_counter()
            if include_args:
                log_function_call(func.__name__, args, kwargs, level)
            try:
                result = await func(*args, **kwargs)
                duration = (time.perf_counter() - start) * 1000
                if include_result:
                    log_function_result(func.__name__, result, duration, level)
                return result
            except Exception as e:
                duration = (time.perf_counter() - start) * 1000
                log_exception(e, {"function": func.__name__, "duration_ms": duration}, "ERROR")
                raise

        import asyncio
        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        return sync_wrapper
    return decorator


# --- Initialization ---

def init_logging() -> None:
    """Initialize logging with default settings."""
    configure_logging()


# Auto-configure on import
init_logging()

__all__ = [
    "configure_logging",
    "get_logger",
    "init_logging",
    "JSONFormatter",
    "ConsoleFormatter",
    "LogContext",
    "bind_context",
    "contextualize",
    "log_function_call",
    "log_function_result",
    "log_exception",
    "log_performance",
    "log_business_event",
    "log_calls",
    "InterceptHandler",
    "setup_stdlib_logging",
]