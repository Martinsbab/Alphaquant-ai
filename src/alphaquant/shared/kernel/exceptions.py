"""
AlphaQuant AI - Shared Kernel Exceptions

Comprehensive exception hierarchy for the AlphaQuant AI platform.
"""

from __future__ import annotations

from typing import Any, Optional
from datetime import datetime
from enum import Enum


class ErrorCode(str, Enum):
    """Standardized error codes."""

    # General
    UNKNOWN_ERROR = "UNKNOWN_ERROR"
    INTERNAL_ERROR = "INTERNAL_ERROR"
    NOT_IMPLEMENTED = "NOT_IMPLEMENTED"
    UNSUPPORTED_OPERATION = "UNSUPPORTED_OPERATION"

    # Validation
    VALIDATION_ERROR = "VALIDATION_ERROR"
    INVALID_INPUT = "INVALID_INPUT"
    INVALID_FORMAT = "INVALID_FORMAT"
    MISSING_REQUIRED_FIELD = "MISSING_REQUIRED_FIELD"
    FIELD_TOO_LONG = "FIELD_TOO_LONG"
    FIELD_TOO_SHORT = "FIELD_TOO_SHORT"
    INVALID_ENUM_VALUE = "INVALID_ENUM_VALUE"
    INVALID_RANGE = "INVALID_RANGE"
    INVALID_PATTERN = "INVALID_PATTERN"

    # Business Rules
    BUSINESS_RULE_VIOLATION = "BUSINESS_RULE_VIOLATION"
    INSUFFICIENT_FUNDS = "INSUFFICIENT_FUNDS"
    INSUFFICIENT_POSITION = "INSUFFICIENT_POSITION"
    POSITION_LIMIT_EXCEEDED = "POSITION_LIMIT_EXCEEDED"
    LEVERAGE_LIMIT_EXCEEDED = "LEVERAGE_LIMIT_EXCEEDED"
    RISK_LIMIT_EXCEEDED = "RISK_LIMIT_EXCEEDED"
    CONCENTRATION_LIMIT_EXCEEDED = "CONCENTRATION_LIMIT_EXCEEDED"
    DAILY_LOSS_LIMIT_EXCEEDED = "DAILY_LOSS_LIMIT_EXCEEDED"
    DRAWDOWN_LIMIT_EXCEEDED = "DRAWDOWN_LIMIT_EXCEEDED"

    # Resources
    NOT_FOUND = "NOT_FOUND"
    ALREADY_EXISTS = "ALREADY_EXISTS"
    RESOURCE_CONFLICT = "RESOURCE_CONFLICT"
    RESOURCE_EXHAUSTED = "RESOURCE_EXHAUSTED"
    RATE_LIMIT_EXCEEDED = "RATE_LIMIT_EXCEEDED"
    QUOTA_EXCEEDED = "QUOTA_EXCEEDED"

    # Concurrency
    CONCURRENCY_ERROR = "CONCURRENCY_ERROR"
    OPTIMISTIC_LOCK_FAILED = "OPTIMISTIC_LOCK_FAILED"
    PESSIMISTIC_LOCK_FAILED = "PESSIMISTIC_LOCK_FAILED"
    DEADLOCK_DETECTED = "DEADLOCK_DETECTED"

    # External Services
    EXTERNAL_SERVICE_ERROR = "EXTERNAL_SERVICE_ERROR"
    EXTERNAL_SERVICE_UNAVAILABLE = "EXTERNAL_SERVICE_UNAVAILABLE"
    EXTERNAL_SERVICE_TIMEOUT = "EXTERNAL_SERVICE_TIMEOUT"
    EXTERNAL_SERVICE_RATE_LIMITED = "EXTERNAL_SERVICE_RATE_LIMITED"
    EXTERNAL_SERVICE_INVALID_RESPONSE = "EXTERNAL_SERVICE_INVALID_RESPONSE"

    # Data Providers
    DATA_PROVIDER_ERROR = "DATA_PROVIDER_ERROR"
    DATA_PROVIDER_UNAVAILABLE = "DATA_PROVIDER_UNAVAILABLE"
    DATA_PROVIDER_RATE_LIMITED = "DATA_PROVIDER_RATE_LIMITED"
    DATA_PROVIDER_INVALID_CREDENTIALS = "DATA_PROVIDER_INVALID_CREDENTIALS"

    # Exchanges
    EXCHANGE_ERROR = "EXCHANGE_ERROR"
    EXCHANGE_UNAVAILABLE = "EXCHANGE_UNAVAILABLE"
    EXCHANGE_REJECTED_ORDER = "EXCHANGE_REJECTED_ORDER"
    EXCHANGE_INSUFFICIENT_LIQUIDITY = "EXCHANGE_INSUFFICIENT_LIQUIDITY"
    EXCHANGE_MARKET_CLOSED = "EXCHANGE_MARKET_CLOSED"
    EXCHANGE_SYMBOL_NOT_FOUND = "EXCHANGE_SYMBOL_NOT_FOUND"
    EXCHANGE_INVALID_ORDER = "EXCHANGE_INVALID_ORDER"

    # Brokers
    BROKER_ERROR = "BROKER_ERROR"
    BROKER_UNAVAILABLE = "BROKER_UNAVAILABLE"
    BROKER_REJECTED_ORDER = "BROKER_REJECTED_ORDER"
    BROKER_INSUFFICIENT_MARGIN = "BROKER_INSUFFICIENT_MARGIN"
    BROKER_ACCOUNT_RESTRICTED = "BROKER_ACCOUNT_RESTRICTED"

    # Data Quality
    DATA_QUALITY_ERROR = "DATA_QUALITY_ERROR"
    INSUFFICIENT_DATA = "INSUFFICIENT_DATA"
    DATA_MISMATCH = "DATA_MISMATCH"
    STALE_DATA = "STALE_DATA"
    MISSING_DATA = "MISSING_DATA"
    OUTLIER_DETECTED = "OUTLIER_DETECTED"
    DATA_CORRUPTION = "DATA_CORRUPTION"

    # Configuration
    CONFIGURATION_ERROR = "CONFIGURATION_ERROR"
    INVALID_CONFIGURATION = "INVALID_CONFIGURATION"
    MISSING_CONFIGURATION = "MISSING_CONFIGURATION"
    CONFIGURATION_CONFLICT = "CONFIGURATION_CONFLICT"

    # Authentication/Authorization
    AUTHENTICATION_ERROR = "AUTHENTICATION_ERROR"
    AUTHORIZATION_ERROR = "AUTHORIZATION_ERROR"
    INVALID_CREDENTIALS = "INVALID_CREDENTIALS"
    TOKEN_EXPIRED = "TOKEN_EXPIRED"
    TOKEN_INVALID = "TOKEN_INVALID"
    INSUFFICIENT_PERMISSIONS = "INSUFFICIENT_PERMISSIONS"
    ACCOUNT_LOCKED = "ACCOUNT_LOCKED"
    ACCOUNT_DISABLED = "ACCOUNT_DISABLED"

    # Timeouts
    TIMEOUT = "TIMEOUT"
    REQUEST_TIMEOUT = "REQUEST_TIMEOUT"
    CONNECTION_TIMEOUT = "CONNECTION_TIMEOUT"
    OPERATION_TIMEOUT = "OPERATION_TIMEOUT"


class AlphaQuantError(Exception):
    """
    Base exception for all AlphaQuant AI errors.

    Provides structured error information with error code, message,
    and optional context data for debugging and monitoring.
    """

    def __init__(
        self,
        message: str,
        code: ErrorCode = ErrorCode.UNKNOWN_ERROR,
        details: Optional[dict[str, Any]] = None,
        cause: Optional[Exception] = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.code = code
        self.details = details or {}
        self.cause = cause
        self.timestamp = datetime.now().astimezone()

    def __str__(self) -> str:
        return f"[{self.code.value}] {self.message}"

    def __repr__(self) -> str:
        return (
            f"{self.__class__.__name__}("
            f"message='{self.message}', "
            f"code={self.code.value}, "
            f"details={self.details}, "
            f"cause={self.cause!r})"
        )

    def to_dict(self) -> dict[str, Any]:
        """Convert exception to dictionary for logging/serialization."""
        return {
            "type": self.__class__.__name__,
            "code": self.code.value,
            "message": self.message,
            "details": self.details,
            "timestamp": self.timestamp.isoformat(),
            "cause": str(self.cause) if self.cause else None,
        }


# --- Domain Exceptions ---

class DomainError(AlphaQuantError):
    """Base exception for domain-level errors."""

    def __init__(
        self,
        message: str,
        code: ErrorCode = ErrorCode.BUSINESS_RULE_VIOLATION,
        details: Optional[dict[str, Any]] = None,
        cause: Optional[Exception] = None,
    ) -> None:
        super().__init__(message, code, details, cause)


class ValidationError(DomainError):
    """Raised when input validation fails."""

    def __init__(
        self,
        message: str,
        field: Optional[str] = None,
        value: Optional[Any] = None,
        details: Optional[dict[str, Any]] = None,
        cause: Optional[Exception] = None,
    ) -> None:
        super().__init__(
            message,
            code=ErrorCode.VALIDATION_ERROR,
            details={**(details or {}), "field": field, "value": str(value) if value is not None else None},
            cause=cause,
        )
        self.field = field
        self.value = value


class BusinessRuleError(DomainError):
    """Raised when a business rule is violated."""

    def __init__(
        self,
        message: str,
        rule: Optional[str] = None,
        details: Optional[dict[str, Any]] = None,
        cause: Optional[Exception] = None,
    ) -> None:
        super().__init__(
            message,
            code=ErrorCode.BUSINESS_RULE_VIOLATION,
            details={**(details or {}), "rule": rule},
            cause=cause,
        )
        self.rule = rule


class NotFoundError(DomainError):
    """Raised when a requested resource is not found."""

    def __init__(
        self,
        message: str,
        resource_type: Optional[str] = None,
        resource_id: Optional[str] = None,
        details: Optional[dict[str, Any]] = None,
        cause: Optional[Exception] = None,
    ) -> None:
        super().__init__(
            message,
            code=ErrorCode.NOT_FOUND,
            details={**(details or {}), "resource_type": resource_type, "resource_id": resource_id},
            cause=cause,
        )
        self.resource_type = resource_type
        self.resource_id = resource_id


class AlreadyExistsError(DomainError):
    """Raised when attempting to create a resource that already exists."""

    def __init__(
        self,
        message: str,
        resource_type: Optional[str] = None,
        resource_id: Optional[str] = None,
        details: Optional[dict[str, Any]] = None,
        cause: Optional[Exception] = None,
    ) -> None:
        super().__init__(
            message,
            code=ErrorCode.ALREADY_EXISTS,
            details={**(details or {}), "resource_type": resource_type, "resource_id": resource_id},
            cause=cause,
        )
        self.resource_type = resource_type
        self.resource_id = resource_id


class ConcurrencyError(DomainError):
    """Raised when a concurrency conflict occurs."""

    def __init__(
        self,
        message: str,
        conflict_type: Optional[str] = None,
        details: Optional[dict[str, Any]] = None,
        cause: Optional[Exception] = None,
    ) -> None:
        super().__init__(
            message,
            code=ErrorCode.CONCURRENCY_ERROR,
            details={**(details or {}), "conflict_type": conflict_type},
            cause=cause,
        )
        self.conflict_type = conflict_type


# --- External Service Exceptions ---

class ExternalServiceError(AlphaQuantError):
    """Base exception for external service errors."""

    def __init__(
        self,
        message: str,
        service: Optional[str] = None,
        code: ErrorCode = ErrorCode.EXTERNAL_SERVICE_ERROR,
        details: Optional[dict[str, Any]] = None,
        cause: Optional[Exception] = None,
    ) -> None:
        super().__init__(
            message,
            code,
            details={**(details or {}), "service": service},
            cause=cause,
        )
        self.service = service


class DataProviderError(ExternalServiceError):
    """Raised when a data provider returns an error."""

    def __init__(
        self,
        message: str,
        provider: Optional[str] = None,
        code: ErrorCode = ErrorCode.DATA_PROVIDER_ERROR,
        details: Optional[dict[str, Any]] = None,
        cause: Optional[Exception] = None,
    ) -> None:
        super().__init__(message, provider, code, details, cause)
        self.provider = provider


class ExchangeError(ExternalServiceError):
    """Raised when an exchange returns an error."""

    def __init__(
        self,
        message: str,
        exchange: Optional[str] = None,
        code: ErrorCode = ErrorCode.EXCHANGE_ERROR,
        details: Optional[dict[str, Any]] = None,
        cause: Optional[Exception] = None,
    ) -> None:
        super().__init__(message, exchange, code, details, cause)
        self.exchange = exchange


class BrokerError(ExternalServiceError):
    """Raised when a broker returns an error."""

    def __init__(
        self,
        message: str,
        broker: Optional[str] = None,
        code: ErrorCode = ErrorCode.BROKER_ERROR,
        details: Optional[dict[str, Any]] = None,
        cause: Optional[Exception] = None,
    ) -> None:
        super().__init__(message, broker, code, details, cause)
        self.broker = broker


# --- Data Quality Exceptions ---

class DataQualityError(DomainError):
    """Base exception for data quality issues."""

    def __init__(
        self,
        message: str,
        code: ErrorCode = ErrorCode.DATA_QUALITY_ERROR,
        details: Optional[dict[str, Any]] = None,
        cause: Optional[Exception] = None,
    ) -> None:
        super().__init__(message, code, details, cause)


class InsufficientDataError(DataQualityError):
    """Raised when there is insufficient data for an operation."""

    def __init__(
        self,
        message: str,
        required: Optional[int] = None,
        available: Optional[int] = None,
        details: Optional[dict[str, Any]] = None,
        cause: Optional[Exception] = None,
    ) -> None:
        super().__init__(
            message,
            code=ErrorCode.INSUFFICIENT_DATA,
            details={**(details or {}), "required": required, "available": available},
            cause=cause,
        )
        self.required = required
        self.available = available


class DataMismatchError(DataQualityError):
    """Raised when data doesn't match expected format or values."""

    def __init__(
        self,
        message: str,
        expected: Optional[str] = None,
        actual: Optional[str] = None,
        details: Optional[dict[str, Any]] = None,
        cause: Optional[Exception] = None,
    ) -> None:
        super().__init__(
            message,
            code=ErrorCode.DATA_MISMATCH,
            details={**(details or {}), "expected": expected, "actual": actual},
            cause=cause,
        )
        self.expected = expected
        self.actual = actual


class StaleDataError(DataQualityError):
    """Raised when data is too old to be reliable."""

    def __init__(
        self,
        message: str,
        data_age: Optional[float] = None,
        max_age: Optional[float] = None,
        details: Optional[dict[str, Any]] = None,
        cause: Optional[Exception] = None,
    ) -> None:
        super().__init__(
            message,
            code=ErrorCode.STALE_DATA,
            details={**(details or {}), "data_age": data_age, "max_age": max_age},
            cause=cause,
        )
        self.data_age = data_age
        self.max_age = max_age


# --- Configuration Exceptions ---

class ConfigurationError(AlphaQuantError):
    """Base exception for configuration errors."""

    def __init__(
        self,
        message: str,
        code: ErrorCode = ErrorCode.CONFIGURATION_ERROR,
        details: Optional[dict[str, Any]] = None,
        cause: Optional[Exception] = None,
    ) -> None:
        super().__init__(message, code, details, cause)


class InvalidConfigurationError(ConfigurationError):
    """Raised when configuration is invalid."""

    def __init__(
        self,
        message: str,
        config_key: Optional[str] = None,
        config_value: Optional[Any] = None,
        details: Optional[dict[str, Any]] = None,
        cause: Optional[Exception] = None,
    ) -> None:
        super().__init__(
            message,
            code=ErrorCode.INVALID_CONFIGURATION,
            details={**(details or {}), "config_key": config_key, "config_value": str(config_value) if config_value is not None else None},
            cause=cause,
        )
        self.config_key = config_key
        self.config_value = config_value


class MissingConfigurationError(ConfigurationError):
    """Raised when required configuration is missing."""

    def __init__(
        self,
        message: str,
        config_key: Optional[str] = None,
        details: Optional[dict[str, Any]] = None,
        cause: Optional[Exception] = None,
    ) -> None:
        super().__init__(
            message,
            code=ErrorCode.MISSING_CONFIGURATION,
            details={**(details or {}), "config_key": config_key},
            cause=cause,
        )
        self.config_key = config_key


# --- Authentication/Authorization Exceptions ---

class AuthenticationError(AlphaQuantError):
    """Raised when authentication fails."""

    def __init__(
        self,
        message: str,
        code: ErrorCode = ErrorCode.AUTHENTICATION_ERROR,
        details: Optional[dict[str, Any]] = None,
        cause: Optional[Exception] = None,
    ) -> None:
        super().__init__(message, code, details, cause)


class AuthorizationError(AlphaQuantError):
    """Raised when authorization fails."""

    def __init__(
        self,
        message: str,
        required_permission: Optional[str] = None,
        code: ErrorCode = ErrorCode.AUTHORIZATION_ERROR,
        details: Optional[dict[str, Any]] = None,
        cause: Optional[Exception] = None,
    ) -> None:
        super().__init__(
            message,
            code,
            details={**(details or {}), "required_permission": required_permission},
            cause=cause,
        )
        self.required_permission = required_permission


class RateLimitError(AlphaQuantError):
    """Raised when rate limit is exceeded."""

    def __init__(
        self,
        message: str,
        limit: Optional[int] = None,
        window: Optional[str] = None,
        retry_after: Optional[float] = None,
        code: ErrorCode = ErrorCode.RATE_LIMIT_EXCEEDED,
        details: Optional[dict[str, Any]] = None,
        cause: Optional[Exception] = None,
    ) -> None:
        super().__init__(
            message,
            code,
            details={**(details or {}), "limit": limit, "window": window, "retry_after": retry_after},
            cause=cause,
        )
        self.limit = limit
        self.window = window
        self.retry_after = retry_after


class TimeoutError(AlphaQuantError):
    """Raised when an operation times out."""

    def __init__(
        self,
        message: str,
        timeout: Optional[float] = None,
        operation: Optional[str] = None,
        code: ErrorCode = ErrorCode.TIMEOUT,
        details: Optional[dict[str, Any]] = None,
        cause: Optional[Exception] = None,
    ) -> None:
        super().__init__(
            message,
            code,
            details={**(details or {}), "timeout": timeout, "operation": operation},
            cause=cause,
        )
        self.timeout = timeout
        self.operation = operation


class ResourceExhaustedError(AlphaQuantError):
    """Raised when a resource is exhausted."""

    def __init__(
        self,
        message: str,
        resource: Optional[str] = None,
        limit: Optional[int] = None,
        code: ErrorCode = ErrorCode.RESOURCE_EXHAUSTED,
        details: Optional[dict[str, Any]] = None,
        cause: Optional[Exception] = None,
    ) -> None:
        super().__init__(
            message,
            code,
            details={**(details or {}), "resource": resource, "limit": limit},
            cause=cause,
        )
        self.resource = resource
        self.limit = limit


# --- Internal Exceptions ---

class InternalError(AlphaQuantError):
    """Raised for unexpected internal errors."""

    def __init__(
        self,
        message: str,
        code: ErrorCode = ErrorCode.INTERNAL_ERROR,
        details: Optional[dict[str, Any]] = None,
        cause: Optional[Exception] = None,
    ) -> None:
        super().__init__(message, code, details, cause)


class NotImplementedError(AlphaQuantError):
    """Raised when a feature is not implemented."""

    def __init__(
        self,
        message: str,
        feature: Optional[str] = None,
        code: ErrorCode = ErrorCode.NOT_IMPLEMENTED,
        details: Optional[dict[str, Any]] = None,
        cause: Optional[Exception] = None,
    ) -> None:
        super().__init__(
            message,
            code,
            details={**(details or {}), "feature": feature},
            cause=cause,
        )
        self.feature = feature


class UnsupportedOperationError(AlphaQuantError):
    """Raised when an operation is not supported."""

    def __init__(
        self,
        message: str,
        operation: Optional[str] = None,
        code: ErrorCode = ErrorCode.UNSUPPORTED_OPERATION,
        details: Optional[dict[str, Any]] = None,
        cause: Optional[Exception] = None,
    ) -> None:
        super().__init__(
            message,
            code,
            details={**(details or {}), "operation": operation},
            cause=cause,
        )
        self.operation = operation


# --- Specific Business Rule Exceptions ---

class InsufficientFundsError(BusinessRuleError):
    """Raised when account has insufficient funds."""

    def __init__(
        self,
        message: str,
        required: Optional[float] = None,
        available: Optional[float] = None,
        currency: Optional[str] = None,
        details: Optional[dict[str, Any]] = None,
        cause: Optional[Exception] = None,
    ) -> None:
        super().__init__(
            message,
            rule="insufficient_funds",
            details={**(details or {}), "required": required, "available": available, "currency": currency},
            cause=cause,
        )
        self.required = required
        self.available = available
        self.currency = currency


class InsufficientPositionError(BusinessRuleError):
    """Raised when position is insufficient for operation."""

    def __init__(
        self,
        message: str,
        symbol: Optional[str] = None,
        required: Optional[float] = None,
        available: Optional[float] = None,
        details: Optional[dict[str, Any]] = None,
        cause: Optional[Exception] = None,
    ) -> None:
        super().__init__(
            message,
            rule="insufficient_position",
            details={**(details or {}), "symbol": symbol, "required": required, "available": available},
            cause=cause,
        )
        self.symbol = symbol
        self.required = required
        self.available = available


class PositionLimitExceededError(BusinessRuleError):
    """Raised when position limit is exceeded."""

    def __init__(
        self,
        message: str,
        symbol: Optional[str] = None,
        limit: Optional[float] = None,
        current: Optional[float] = None,
        details: Optional[dict[str, Any]] = None,
        cause: Optional[Exception] = None,
    ) -> None:
        super().__init__(
            message,
            rule="position_limit_exceeded",
            details={**(details or {}), "symbol": symbol, "limit": limit, "current": current},
            cause=cause,
        )
        self.symbol = symbol
        self.limit = limit
        self.current = current


class LeverageLimitExceededError(BusinessRuleError):
    """Raised when leverage limit is exceeded."""

    def __init__(
        self,
        message: str,
        limit: Optional[float] = None,
        current: Optional[float] = None,
        details: Optional[dict[str, Any]] = None,
        cause: Optional[Exception] = None,
    ) -> None:
        super().__init__(
            message,
            rule="leverage_limit_exceeded",
            details={**(details or {}), "limit": limit, "current": current},
            cause=cause,
        )
        self.limit = limit
        self.current = current


class RiskLimitExceededError(BusinessRuleError):
    """Raised when risk limit is exceeded."""

    def __init__(
        self,
        message: str,
        limit_type: Optional[str] = None,
        limit: Optional[float] = None,
        current: Optional[float] = None,
        details: Optional[dict[str, Any]] = None,
        cause: Optional[Exception] = None,
    ) -> None:
        super().__init__(
            message,
            rule="risk_limit_exceeded",
            details={**(details or {}), "limit_type": limit_type, "limit": limit, "current": current},
            cause=cause,
        )
        self.limit_type = limit_type
        self.limit = limit
        self.current = current


class ConcentrationLimitExceededError(BusinessRuleError):
    """Raised when concentration limit is exceeded."""

    def __init__(
        self,
        message: str,
        symbol: Optional[str] = None,
        limit: Optional[float] = None,
        current: Optional[float] = None,
        details: Optional[dict[str, Any]] = None,
        cause: Optional[Exception] = None,
    ) -> None:
        super().__init__(
            message,
            rule="concentration_limit_exceeded",
            details={**(details or {}), "symbol": symbol, "limit": limit, "current": current},
            cause=cause,
        )
        self.symbol = symbol
        self.limit = limit
        self.current = current


class DailyLossLimitExceededError(BusinessRuleError):
    """Raised when daily loss limit is exceeded."""

    def __init__(
        self,
        message: str,
        limit: Optional[float] = None,
        current: Optional[float] = None,
        details: Optional[dict[str, Any]] = None,
        cause: Optional[Exception] = None,
    ) -> None:
        super().__init__(
            message,
            rule="daily_loss_limit_exceeded",
            details={**(details or {}), "limit": limit, "current": current},
            cause=cause,
        )
        self.limit = limit
        self.current = current


class DrawdownLimitExceededError(BusinessRuleError):
    """Raised when drawdown limit is exceeded."""

    def __init__(
        self,
        message: str,
        limit: Optional[float] = None,
        current: Optional[float] = None,
        details: Optional[dict[str, Any]] = None,
        cause: Optional[Exception] = None,
    ) -> None:
        super().__init__(
            message,
            rule="drawdown_limit_exceeded",
            details={**(details or {}), "limit": limit, "current": current},
            cause=cause,
        )
        self.limit = limit
        self.current = current


class DatabaseError(AlphaQuantError):
    """Base exception for database and persistence errors."""

    def __init__(
        self,
        message: str,
        code: ErrorCode = ErrorCode.INTERNAL_ERROR,
        details: Optional[dict[str, Any]] = None,
        cause: Optional[Exception] = None,
    ) -> None:
        super().__init__(message, code, details, cause)


# --- Export ---

__all__ = [
    # Error Codes
    "ErrorCode",
    # Base Exceptions
    "AlphaQuantError",
    "DomainError",
    "ValidationError",
    "BusinessRuleError",
    "NotFoundError",
    "AlreadyExistsError",
    "ConcurrencyError",
    "DatabaseError",
    # External Service Exceptions
    "ExternalServiceError",
    "DataProviderError",
    "ExchangeError",
    "BrokerError",
    # Data Quality Exceptions
    "DataQualityError",
    "InsufficientDataError",
    "DataMismatchError",
    "StaleDataError",
    # Configuration Exceptions
    "ConfigurationError",
    "InvalidConfigurationError",
    "MissingConfigurationError",
    # Auth Exceptions
    "AuthenticationError",
    "AuthorizationError",
    "RateLimitError",
    "TimeoutError",
    "ResourceExhaustedError",
    # Internal Exceptions
    "InternalError",
    "NotImplementedError",
    "UnsupportedOperationError",
    # Specific Business Rules
    "InsufficientFundsError",
    "InsufficientPositionError",
    "PositionLimitExceededError",
    "LeverageLimitExceededError",
    "RiskLimitExceededError",
    "ConcentrationLimitExceededError",
    "DailyLossLimitExceededError",
    "DrawdownLimitExceededError",
]