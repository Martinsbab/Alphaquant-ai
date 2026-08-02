"""
AlphaQuant AI - Utility Exceptions

Specialized exception hierarchy for utility modules (time parsing, validation, formatting).
"""

from __future__ import annotations

from typing import Any, Optional

from alphaquant.shared.kernel.exceptions import AlphaQuantError, ErrorCode


class UtilityError(AlphaQuantError):
    """Base exception for utility operation failures."""

    def __init__(
        self,
        message: str,
        code: ErrorCode = ErrorCode.INTERNAL_ERROR,
        details: Optional[dict[str, Any]] = None,
        cause: Optional[Exception] = None,
    ) -> None:
        super().__init__(message, code, details, cause)


class InvalidTimezoneError(UtilityError):
    """Raised when an unrecognized or invalid timezone string is supplied."""

    def __init__(self, timezone_str: str, message: Optional[str] = None) -> None:
        self.timezone_str = timezone_str
        msg = message or f"Invalid or unknown timezone string: '{timezone_str}'"
        super().__init__(msg, code=ErrorCode.INVALID_INPUT, details={"timezone": timezone_str})


class TimeFormatError(UtilityError):
    """Raised when a date/time string cannot be parsed into a datetime object."""

    def __init__(self, value: str, expected_format: Optional[str] = None) -> None:
        self.value = value
        self.expected_format = expected_format
        msg = f"Failed to parse datetime from string '{value}'"
        if expected_format:
            msg += f" with expected format '{expected_format}'"
        super().__init__(
            msg,
            code=ErrorCode.INVALID_FORMAT,
            details={"value": value, "expected_format": expected_format},
        )


class UtilityValidationError(UtilityError):
    """Raised when input parameter validation fails in utility functions."""

    def __init__(self, message: str, parameter: Optional[str] = None, value: Optional[Any] = None) -> None:
        self.parameter = parameter
        self.value = value
        super().__init__(
            message,
            code=ErrorCode.VALIDATION_ERROR,
            details={"parameter": parameter, "value": str(value) if value is not None else None},
        )


class FormattingError(UtilityError):
    """Raised when text or numeric formatting fails."""

    def __init__(self, message: str, value: Optional[Any] = None) -> None:
        self.value = value
        super().__init__(
            message,
            code=ErrorCode.INVALID_FORMAT,
            details={"value": str(value) if value is not None else None},
        )


__all__ = [
    "UtilityError",
    "InvalidTimezoneError",
    "TimeFormatError",
    "UtilityValidationError",
    "FormattingError",
]
