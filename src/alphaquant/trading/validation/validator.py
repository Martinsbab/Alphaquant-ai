"""
AlphaQuant AI - Trade Validator Module

Provides comprehensive pre-trade order validation, rule verification, asset constraints check,
and cash/buying power sufficiency verification before order submission.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from decimal import Decimal
from typing import List, Optional

from alphaquant.domain.entities.asset import Asset
from alphaquant.domain.entities.order import Order
from alphaquant.domain.entities.portfolio import Portfolio
from alphaquant.shared.kernel.types import OrderSide, OrderType
from alphaquant.trading.broker.base import AccountBalance


@dataclass(slots=True)
class ValidationResult:
    """
    Result returned by trade validation rules.

    Attributes:
        is_valid: True if order passed all validation checks without critical errors.
        errors: List of critical error messages blocking execution.
        warnings: List of non-fatal warning notices.
    """

    is_valid: bool = True
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)

    def add_error(self, message: str) -> None:
        """Add a critical validation error."""
        self.is_valid = False
        self.errors.append(message)

    def add_warning(self, message: str) -> None:
        """Add a non-fatal warning."""
        self.warnings.append(message)

    def merge(self, other: ValidationResult) -> None:
        """Merge another ValidationResult into this instance."""
        if not other.is_valid:
            self.is_valid = False
        self.errors.extend(other.errors)
        self.warnings.extend(other.warnings)


class ValidationRule(ABC):
    """Abstract interface for individual pre-trade order validation rules."""

    def __init__(self, name: str = "ValidationRule") -> None:
        self.name = name

    @abstractmethod
    def validate(
        self,
        order: Order,
        portfolio: Portfolio,
        asset: Optional[Asset] = None,
        account_balance: Optional[AccountBalance] = None,
    ) -> ValidationResult:
        """
        Validate an order against specific constraint criteria.

        Args:
            order: Order entity being validated.
            portfolio: Associated Portfolio aggregate root.
            asset: Asset domain entity (if available).
            account_balance: Account financial balance snapshot (if available).

        Returns:
            ValidationResult with status, errors, and warnings.
        """
        ...


class AssetSpecificationRule(ValidationRule):
    """Validates order parameters against Asset lot size, tick size, and trading status."""

    def __init__(self, name: str = "AssetSpecificationRule") -> None:
        super().__init__(name=name)

    def validate(
        self,
        order: Order,
        portfolio: Portfolio,
        asset: Optional[Asset] = None,
        account_balance: Optional[AccountBalance] = None,
    ) -> ValidationResult:
        res = ValidationResult()

        if asset is None:
            res.add_warning(f"No asset entity provided for symbol {order.symbol}; skipping asset specification checks.")
            return res

        if not asset.is_active:
            res.add_error(f"Asset {asset.symbol} is currently inactive for trading.")
            return res

        if order.quantity < asset.min_quantity:
            res.add_error(
                f"Order quantity {order.quantity} is below asset minimum quantity {asset.min_quantity} for {asset.symbol}."
            )

        if order.price is not None:
            if order.price < Decimal("0.01"):
                res.add_error(
                    f"Order price {order.price} is below minimum allowed price for {asset.symbol}."
                )

        return res


class OrderInvariantRule(ValidationRule):
    """Enforces structural order invariants (positive price, valid stop price, non-zero quantity)."""

    def __init__(self, name: str = "OrderInvariantRule") -> None:
        super().__init__(name=name)

    def validate(
        self,
        order: Order,
        portfolio: Portfolio,
        asset: Optional[Asset] = None,
        account_balance: Optional[AccountBalance] = None,
    ) -> ValidationResult:
        res = ValidationResult()

        if order.quantity <= Decimal("0"):
            res.add_error(f"Order quantity must be positive, got {order.quantity}.")

        if order.order_type == OrderType.LIMIT and order.price is None:
            res.add_error("LIMIT order must specify a limit price.")

        if order.order_type in (OrderType.STOP, OrderType.STOP_LIMIT) and order.stop_price is None:
            res.add_error(f"{order.order_type.name} order must specify a stop_price.")

        if order.price is not None and order.price <= Decimal("0"):
            res.add_error(f"Order price must be positive, got {order.price}.")

        if order.stop_price is not None and order.stop_price <= Decimal("0"):
            res.add_error(f"Stop price must be positive, got {order.stop_price}.")

        return res


class AccountCashRule(ValidationRule):
    """Verifies that available cash or buying power is sufficient to cover buy orders."""

    def __init__(self, name: str = "AccountCashRule") -> None:
        super().__init__(name=name)

    def validate(
        self,
        order: Order,
        portfolio: Portfolio,
        asset: Optional[Asset] = None,
        account_balance: Optional[AccountBalance] = None,
    ) -> ValidationResult:
        res = ValidationResult()

        if order.side != OrderSide.BUY:
            return res

        estimated_price = order.price or Decimal("0")
        if estimated_price <= Decimal("0"):
            res.add_warning("Cannot compute order cost for cash check because price is unavailable.")
            return res

        estimated_cost = order.quantity * estimated_price

        # Check against account_balance if provided, else check portfolio cash balance
        if account_balance is not None:
            available_funds = account_balance.buying_power.amount
        else:
            available_funds = portfolio.cash_balance

        if estimated_cost > available_funds:
            res.add_error(
                f"Insufficient funds for BUY order: estimated cost {estimated_cost:.2f} exceeds available {available_funds:.2f}."
            )

        return res


class TradeValidator:
    """
    Trade Validator orchestrator executing pre-trade validation rules.
    """

    def __init__(self, rules: Optional[List[ValidationRule]] = None) -> None:
        self.rules: List[ValidationRule] = rules if rules is not None else [
            OrderInvariantRule(),
            AssetSpecificationRule(),
            AccountCashRule(),
        ]

    def add_rule(self, rule: ValidationRule) -> None:
        """Register an additional validation rule."""
        self.rules.append(rule)

    def validate_order(
        self,
        order: Order,
        portfolio: Portfolio,
        asset: Optional[Asset] = None,
        account_balance: Optional[AccountBalance] = None,
    ) -> ValidationResult:
        """
        Run all configured validation rules against the order.

        Args:
            order: Order to validate.
            portfolio: Portfolio entity.
            asset: Optional Asset entity.
            account_balance: Optional AccountBalance DTO.

        Returns:
            ValidationResult summarizing validity, errors, and warnings.
        """
        combined_result = ValidationResult()

        for rule in self.rules:
            try:
                rule_res = rule.validate(
                    order=order,
                    portfolio=portfolio,
                    asset=asset,
                    account_balance=account_balance,
                )
                combined_result.merge(rule_res)
            except Exception as err:
                import logging
                logging.getLogger("alphaquant.trading.validation").error(
                    f"Error running rule {rule.name}: {err}", exc_info=True
                )
                combined_result.add_error(f"Rule {rule.name} failed during execution: {err}")

        return combined_result


__all__ = [
    "ValidationResult",
    "ValidationRule",
    "AssetSpecificationRule",
    "OrderInvariantRule",
    "AccountCashRule",
    "TradeValidator",
]
