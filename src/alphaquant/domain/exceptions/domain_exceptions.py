"""
AlphaQuant AI - Domain Exceptions

Rich hierarchy of domain-specific exceptions for business rule violations,
entity validation failures, and invariant check errors.
"""

from __future__ import annotations

from typing import Any, Optional
from uuid import UUID

from alphaquant.shared.kernel.exceptions import DomainError


class AssetNotFoundError(DomainError):
    """Raised when a requested asset or symbol cannot be found."""

    def __init__(self, symbol: str, message: Optional[str] = None) -> None:
        """
        Initialize AssetNotFoundError.

        Args:
            symbol: The asset symbol that was not found.
            message: Optional detailed error message.
        """
        self.symbol = symbol
        msg = message or f"Asset with symbol '{symbol}' was not found in the domain."
        super().__init__(msg, details={"symbol": symbol})


class InvalidOrderError(DomainError):
    """Raised when order parameters or state transition violate domain rules."""

    def __init__(self, message: str, order_id: Optional[UUID] = None, details: Optional[dict[str, Any]] = None) -> None:
        """
        Initialize InvalidOrderError.

        Args:
            message: Explanation of why the order is invalid.
            order_id: Optional UUID of the invalid order.
            details: Optional dictionary of context parameters.
        """
        self.order_id = order_id
        error_details = details or {}
        if order_id is not None:
            error_details["order_id"] = str(order_id)
        super().__init__(message, details=error_details)


class OrderExecutionError(DomainError):
    """Raised when an order execution or submission fails at the domain level."""

    def __init__(self, message: str, order_id: UUID, reason: Optional[str] = None) -> None:
        """
        Initialize OrderExecutionError.

        Args:
            message: Summary error message.
            order_id: The UUID of the order that failed execution.
            reason: Specific reason for the execution failure.
        """
        self.order_id = order_id
        self.reason = reason
        details = {"order_id": str(order_id)}
        if reason:
            details["reason"] = reason
        super().__init__(message, details=details)


class InsufficientFundsError(DomainError):
    """Raised when a portfolio does not have sufficient cash or margin for an operation."""

    def __init__(self, required: Any, available: Any, currency: str = "USD") -> None:
        """
        Initialize InsufficientFundsError.

        Args:
            required: Required monetary amount or quantity.
            available: Available monetary amount or quantity.
            currency: Currency code.
        """
        self.required = required
        self.available = available
        self.currency = currency
        message = (
            f"Insufficient funds: required {required} {currency}, "
            f"but only {available} {currency} is available."
        )
        super().__init__(
            message,
            details={
                "required": str(required),
                "available": str(available),
                "currency": currency,
            },
        )


class PositionNotFoundError(DomainError):
    """Raised when a specified position is not present in a portfolio."""

    def __init__(self, symbol: str, portfolio_id: Optional[UUID] = None) -> None:
        """
        Initialize PositionNotFoundError.

        Args:
            symbol: Position asset symbol.
            portfolio_id: Optional portfolio UUID.
        """
        self.symbol = symbol
        self.portfolio_id = portfolio_id
        details: dict[str, Any] = {"symbol": symbol}
        if portfolio_id is not None:
            details["portfolio_id"] = str(portfolio_id)
            message = f"Position for symbol '{symbol}' not found in portfolio '{portfolio_id}'."
        else:
            message = f"Position for symbol '{symbol}' not found."
        super().__init__(message, details=details)


class RiskLimitViolationError(DomainError):
    """Raised when an order or portfolio action violates defined risk limits."""

    def __init__(
        self,
        limit_name: str,
        current_value: float,
        limit_value: float,
        message: Optional[str] = None,
    ) -> None:
        """
        Initialize RiskLimitViolationError.

        Args:
            limit_name: Name of the risk limit (e.g. 'MaxDrawdown', 'MaxPositionSize').
            current_value: Observed value causing the violation.
            limit_value: Threshold limit value.
            message: Optional custom message.
        """
        self.limit_name = limit_name
        self.current_value = current_value
        self.limit_value = limit_value
        msg = message or (
            f"Risk limit violation for '{limit_name}': "
            f"current value {current_value} breaches threshold {limit_value}."
        )
        super().__init__(
            msg,
            details={
                "limit_name": limit_name,
                "current_value": current_value,
                "limit_value": limit_value,
            },
        )


class PortfolioOptimizationError(DomainError):
    """Raised when portfolio optimization calculation fails or produces illegal weights."""

    def __init__(self, message: str, method: Optional[str] = None) -> None:
        """
        Initialize PortfolioOptimizationError.

        Args:
            message: Description of the optimization error.
            method: Name of the optimization method used.
        """
        self.method = method
        details = {"method": method} if method else {}
        super().__init__(message, details=details)


class InvalidStrategyStateError(DomainError):
    """Raised when strategy lifecycle transition is invalid."""

    def __init__(self, strategy_id: UUID, current_state: str, target_state: str) -> None:
        """
        Initialize InvalidStrategyStateError.

        Args:
            strategy_id: Strategy UUID.
            current_state: Current strategy status.
            target_state: Target state attempted.
        """
        self.strategy_id = strategy_id
        self.current_state = current_state
        self.target_state = target_state
        message = (
            f"Invalid strategy state transition for '{strategy_id}': "
            f"cannot transition from '{current_state}' to '{target_state}'."
        )
        super().__init__(
            message,
            details={
                "strategy_id": str(strategy_id),
                "current_state": current_state,
                "target_state": target_state,
            },
        )


class SignalGenerationError(DomainError):
    """Raised when signal calculation is corrupted or missing required features."""

    def __init__(self, strategy_id: UUID, symbol: str, reason: str) -> None:
        """
        Initialize SignalGenerationError.

        Args:
            strategy_id: Strategy UUID generating the signal.
            symbol: Asset symbol for the signal.
            reason: Explanation of the signal generation failure.
        """
        self.strategy_id = strategy_id
        self.symbol = symbol
        self.reason = reason
        message = (
            f"Failed to generate signal for symbol '{symbol}' "
            f"in strategy '{strategy_id}': {reason}"
        )
        super().__init__(
            message,
            details={
                "strategy_id": str(strategy_id),
                "symbol": symbol,
                "reason": reason,
            },
        )


__all__ = [
    "AssetNotFoundError",
    "InvalidOrderError",
    "OrderExecutionError",
    "InsufficientFundsError",
    "PositionNotFoundError",
    "RiskLimitViolationError",
    "PortfolioOptimizationError",
    "InvalidStrategyStateError",
    "SignalGenerationError",
]
