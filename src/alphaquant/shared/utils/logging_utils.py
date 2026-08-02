"""
AlphaQuant AI - Structured Logging & Auditing Utilities

Provides structured logger configurator, credential masking, context binding,
and execution timing decorators.
"""

from __future__ import annotations

import functools
import logging
import time
from typing import Any, Callable, Dict, Optional, TypeVar
from loguru import logger

T = TypeVar("T")


def mask_secret(secret_str: str, visible_chars: int = 4) -> str:
    """
    Mask sensitive API keys or credentials, exposing only trailing visible characters.

    Args:
        secret_str: Sensitive string.
        visible_chars: Number of unmasked trailing characters.

    Returns:
        Masked string (e.g. '****1234').
    """
    if not secret_str:
        return ""
    if len(secret_str) <= visible_chars:
        return "*" * len(secret_str)
    return "*" * (len(secret_str) - visible_chars) + secret_str[-visible_chars:]


def mask_dict_secrets(data: Dict[str, Any], secret_keys: Optional[set[str]] = None) -> Dict[str, Any]:
    """
    Recursively mask dictionary fields containing secret keys.

    Args:
        data: Input dictionary.
        secret_keys: Set of lowercase field names to mask (defaults to common auth keys).

    Returns:
        New dictionary with secrets masked.
    """
    keys_to_mask = secret_keys or {
        "password", "secret", "api_key", "token", "access_token",
        "secret_key", "auth", "authorization", "hashed_password"
    }

    masked: Dict[str, Any] = {}
    for key, value in data.items():
        key_lower = key.lower()
        if any(sec in key_lower for sec in keys_to_mask):
            if isinstance(value, str):
                masked[key] = mask_secret(value)
            else:
                masked[key] = "***MASKED***"
        elif isinstance(value, dict):
            masked[key] = mask_dict_secrets(value, keys_to_mask)
        else:
            masked[key] = value

    return masked


def log_execution_time(logger_name: Optional[str] = None, level: str = "INFO") -> Callable:
    """
    Decorator measuring synchronous function execution time in milliseconds.

    Usage:
        @log_execution_time()
        def heavy_computation():
            ...
    """
    def decorator(func: Callable[..., T]) -> Callable[..., T]:
        @functools.wraps(func)
        def wrapper(*args: Any, **kwargs: Any) -> T:
            start_time = time.perf_counter()
            log = logger.bind(func_name=func.__qualname__)
            try:
                result = func(*args, **kwargs)
                elapsed_ms = (time.perf_counter() - start_time) * 1000.0
                log.log(level, f"Function '{func.__qualname__}' executed in {elapsed_ms:.2f} ms")
                return result
            except Exception as e:
                elapsed_ms = (time.perf_counter() - start_time) * 1000.0
                log.error(f"Function '{func.__qualname__}' failed after {elapsed_ms:.2f} ms with error: {e}")
                raise

        return wrapper
    return decorator


def log_async_execution_time(logger_name: Optional[str] = None, level: str = "INFO") -> Callable:
    """
    Decorator measuring asynchronous coroutine execution time in milliseconds.

    Usage:
        @log_async_execution_time()
        async def fetch_data():
            ...
    """
    def decorator(func: Callable[..., Any]) -> Callable[..., Any]:
        @functools.wraps(func)
        async def wrapper(*args: Any, **kwargs: Any) -> Any:
            start_time = time.perf_counter()
            log = logger.bind(func_name=func.__qualname__)
            try:
                result = await func(*args, **kwargs)
                elapsed_ms = (time.perf_counter() - start_time) * 1000.0
                log.log(level, f"Async function '{func.__qualname__}' executed in {elapsed_ms:.2f} ms")
                return result
            except Exception as e:
                elapsed_ms = (time.perf_counter() - start_time) * 1000.0
                log.error(f"Async function '{func.__qualname__}' failed after {elapsed_ms:.2f} ms with error: {e}")
                raise

        return wrapper
    return decorator


class InterceptHandler(logging.Handler):
    """
    Standard library logging handler intercepting and forwarding Python stdlib logs to Loguru.
    """

    def emit(self, record: logging.LogRecord) -> None:
        try:
            level = logger.level(record.levelname).name
        except ValueError:
            level = record.levelno

        frame, depth = logging.currentframe(), 2
        while frame and frame.f_code.co_filename == logging.__file__:
            frame = frame.f_back  # type: ignore
            depth += 1

        logger.opt(depth=depth, exception=record.exc_info).log(level, record.getMessage())


__all__ = [
    "mask_secret",
    "mask_dict_secrets",
    "log_execution_time",
    "log_async_execution_time",
    "InterceptHandler",
]
