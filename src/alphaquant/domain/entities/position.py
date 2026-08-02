"""
AlphaQuant AI - Position Domain Entity

Represents an active or closed market position in a portfolio.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Optional

from alphaquant.domain.exceptions.domain_exceptions import InvalidOrderError
from alphaquant.shared.kernel.types import (
    Currency,
    EntityId,
    Money,
    OrderSide,
    Percentage,
    PortfolioId,
    Symbol,
    Timestamp,
    now_utc,
)
from alphaquant.shared.kernel.utils import generate_id, round_price, round_quantity


@dataclass
class Position:
    """
    Position domain entity.

    Tracks quantity, cost basis, mark price, unrealized/realized PnL,
    and side (LONG/SHORT).
    """

    portfolio_id: PortfolioId
    symbol: Symbol
    quantity: Decimal
    average_entry_price: Decimal
    current_price: Decimal
    currency: Currency = Currency("USD")
    realized_pnl_amount: Decimal = Decimal("0")
    id: EntityId = field(default_factory=lambda: EntityId(generate_id()))
    created_at: Timestamp = field(default_factory=lambda: Timestamp(now_utc()))
    updated_at: Timestamp = field(default_factory=lambda: Timestamp(now_utc()))

    def __post_init__(self) -> None:
        """Validate position state."""
        if self.quantity < Decimal("0"):
            raise InvalidOrderError(f"Position quantity cannot be negative: {self.quantity}")
        if self.average_entry_price <= Decimal("0"):
            raise InvalidOrderError(f"Average entry price must be positive: {self.average_entry_price}")

    @property
    def side(self) -> str:
        """Determine position side: LONG, SHORT, or FLAT."""
        if self.quantity > Decimal("0"):
            return "LONG"
        elif self.quantity < Decimal("0"):
            return "SHORT"
        return "FLAT"

    @property
    def is_long(self) -> bool:
        """Check if position is LONG."""
        return self.quantity > Decimal("0")

    @property
    def is_short(self) -> bool:
        """Check if position is SHORT."""
        return self.quantity < Decimal("0")

    @property
    def is_closed(self) -> bool:
        """Check if position is FLAT (closed)."""
        return self.quantity == Decimal("0")

    @property
    def market_value(self) -> Money:
        """Calculate market value of current position."""
        return Money(amount=abs(self.quantity) * self.current_price, currency=self.currency)

    @property
    def cost_basis(self) -> Money:
        """Calculate total initial cost basis of the position."""
        return Money(amount=abs(self.quantity) * self.average_entry_price, currency=self.currency)

    @property
    def unrealized_pnl(self) -> Money:
        """
        Calculate current unrealized profit/loss.

        LONG: (current_price - average_entry_price) * quantity
        SHORT: (average_entry_price - current_price) * quantity
        """
        if self.is_long:
            pnl = (self.current_price - self.average_entry_price) * self.quantity
        elif self.is_short:
            pnl = (self.average_entry_price - self.current_price) * abs(self.quantity)
        else:
            pnl = Decimal("0")
        return Money(amount=pnl, currency=self.currency)

    @property
    def realized_pnl(self) -> Money:
        """Get accumulated realized PnL."""
        return Money(amount=self.realized_pnl_amount, currency=self.currency)

    @property
    def total_pnl(self) -> Money:
        """Total PnL (realized + unrealized)."""
        return self.realized_pnl + self.unrealized_pnl

    def update_price(self, price: Decimal) -> None:
        """
        Update mark price of position.

        Args:
            price: New market price.
        """
        if price <= Decimal("0"):
            raise InvalidOrderError(f"Mark price must be positive: {price}")
        self.current_price = round_price(price)
        self.updated_at = Timestamp(now_utc())

    def increase(self, quantity: Decimal, price: Decimal) -> None:
        """
        Increase position size and update average cost basis.

        Args:
            quantity: Additional quantity.
            price: Execution price.
        """
        if quantity <= Decimal("0"):
            raise InvalidOrderError(f"Increase quantity must be positive: {quantity}")

        total_cost = (self.quantity * self.average_entry_price) + (quantity * price)
        new_quantity = self.quantity + quantity
        self.average_entry_price = round_price(total_cost / new_quantity)
        self.quantity = round_quantity(new_quantity)
        self.current_price = round_price(price)
        self.updated_at = Timestamp(now_utc())

    def decrease(self, quantity: Decimal, price: Decimal) -> Money:
        """
        Decrease position size and realize PnL.

        Args:
            quantity: Quantity to reduce.
            price: Execution price.

        Returns:
            Realized PnL Money object for this reduction.

        Raises:
            InvalidOrderError: If reduction quantity exceeds current position quantity.
        """
        if quantity <= Decimal("0"):
            raise InvalidOrderError(f"Decrease quantity must be positive: {quantity}")
        if quantity > abs(self.quantity):
            raise InvalidOrderError(
                f"Cannot reduce position of size {self.quantity} by {quantity}"
            )

        if self.is_long:
            pnl_amount = (price - self.average_entry_price) * quantity
        else:
            pnl_amount = (self.average_entry_price - price) * quantity

        self.realized_pnl_amount += pnl_amount
        self.quantity = round_quantity(self.quantity - quantity)
        self.current_price = round_price(price)
        self.updated_at = Timestamp(now_utc())

        return Money(amount=pnl_amount, currency=self.currency)

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Position):
            return NotImplemented
        return self.id == other.id

    def __hash__(self) -> int:
        return hash(self.id)
