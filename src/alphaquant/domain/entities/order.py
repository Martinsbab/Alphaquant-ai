"""
AlphaQuant AI - Order Domain Entity

Aggregate root representing an order in the trading workflow.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from typing import List, Optional

from alphaquant.domain.entities.trade import Trade
from alphaquant.domain.exceptions.domain_exceptions import InvalidOrderError
from alphaquant.shared.kernel.types import (
    Currency,
    Money,
    OrderId,
    OrderSide,
    OrderStatus,
    OrderType,
    PortfolioId,
    StrategyId,
    Symbol,
    TimeInForce,
    Timestamp,
    TradeId,
    now_utc,
)
from alphaquant.shared.kernel.utils import generate_id, round_price, round_quantity


@dataclass
class Order:
    """
    Order aggregate root entity.

    Manages state transitions, execution updates, average price calculations,
    and validation invariants for orders.
    """

    portfolio_id: PortfolioId
    symbol: Symbol
    side: OrderSide
    order_type: OrderType
    quantity: Decimal
    price: Optional[Decimal] = None
    stop_price: Optional[Decimal] = None
    time_in_force: TimeInForce = TimeInForce.GTC
    strategy_id: Optional[StrategyId] = None
    status: OrderStatus = OrderStatus.PENDING
    filled_quantity: Decimal = Decimal("0")
    average_fill_price: Decimal = Decimal("0")
    commission_paid: Decimal = Decimal("0")
    id: OrderId = field(default_factory=lambda: OrderId(generate_id()))
    created_at: Timestamp = field(default_factory=lambda: Timestamp(now_utc()))
    updated_at: Timestamp = field(default_factory=lambda: Timestamp(now_utc()))
    trades: List[Trade] = field(default_factory=list)

    def __post_init__(self) -> None:
        """Validate invariants upon initialization."""
        self._validate_invariants()

    def _validate_invariants(self) -> None:
        """Enforce domain invariants for order configuration."""
        if self.quantity <= Decimal("0"):
            raise InvalidOrderError(
                f"Order quantity must be positive, got {self.quantity}",
                order_id=self.id,
            )

        if self.order_type == OrderType.LIMIT and self.price is None:
            raise InvalidOrderError(
                "LIMIT order must specify a price",
                order_id=self.id,
            )

        if self.order_type in (OrderType.STOP, OrderType.STOP_LIMIT) and self.stop_price is None:
            raise InvalidOrderError(
                f"{self.order_type.name} order must specify a stop_price",
                order_id=self.id,
            )

        if self.price is not None and self.price <= Decimal("0"):
            raise InvalidOrderError(
                f"Order price must be positive, got {self.price}",
                order_id=self.id,
            )

    @property
    def remaining_quantity(self) -> Decimal:
        """Get remaining quantity to fill."""
        return self.quantity - self.filled_quantity

    @property
    def is_active(self) -> bool:
        """Check if order is in an active state."""
        return self.status.is_active

    @property
    def is_filled(self) -> bool:
        """Check if order is completely filled."""
        return self.status == OrderStatus.FILLED

    @property
    def is_terminal(self) -> bool:
        """Check if order is in a terminal state."""
        return self.status.is_terminal

    def submit(self) -> None:
        """Transition order to SUBMITTED status."""
        if self.status != OrderStatus.PENDING:
            raise InvalidOrderError(
                f"Cannot submit order in state {self.status.name}",
                order_id=self.id,
            )
        self.status = OrderStatus.SUBMITTED
        self.updated_at = Timestamp(now_utc())

    def apply_fill(
        self,
        fill_quantity: Decimal,
        fill_price: Decimal,
        commission: Decimal = Decimal("0"),
        currency: Currency = Currency("USD"),
    ) -> Trade:
        """
        Record a trade execution fill for this order.

        Args:
            fill_quantity: Executed quantity.
            fill_price: Execution price.
            commission: Commission fee paid.
            currency: Currency of commission.

        Returns:
            The generated Trade entity.

        Raises:
            InvalidOrderError: If fill quantity exceeds remaining order quantity.
        """
        if self.is_terminal:
            raise InvalidOrderError(
                f"Cannot fill order {self.id} in terminal state {self.status.name}",
                order_id=self.id,
            )

        if fill_quantity <= Decimal("0"):
            raise InvalidOrderError(
                f"Fill quantity must be positive, got {fill_quantity}",
                order_id=self.id,
            )

        if fill_quantity > self.remaining_quantity:
            raise InvalidOrderError(
                f"Fill quantity {fill_quantity} exceeds remaining order quantity {self.remaining_quantity}",
                order_id=self.id,
            )

        # Update average fill price
        total_value = (self.filled_quantity * self.average_fill_price) + (fill_quantity * fill_price)
        new_filled_quantity = self.filled_quantity + fill_quantity
        self.average_fill_price = round_price(total_value / new_filled_quantity)
        self.filled_quantity = round_quantity(new_filled_quantity)
        self.commission_paid += commission

        if self.filled_quantity == self.quantity:
            self.status = OrderStatus.FILLED
        else:
            self.status = OrderStatus.PARTIALLY_FILLED

        self.updated_at = Timestamp(now_utc())

        trade = Trade(
            order_id=self.id,
            portfolio_id=self.portfolio_id,
            symbol=self.symbol,
            side=self.side,
            quantity=fill_quantity,
            price=fill_price,
            commission=Money(amount=commission, currency=currency),
            executed_at=Timestamp(now_utc()),
        )
        self.trades.append(trade)
        return trade

    def cancel(self, reason: str = "User requested") -> None:
        """
        Cancel an active order.

        Args:
            reason: Cancellation reason.

        Raises:
            InvalidOrderError: If order is in a terminal state.
        """
        if self.is_terminal:
            raise InvalidOrderError(
                f"Cannot cancel order in terminal state {self.status.name}",
                order_id=self.id,
            )
        self.status = OrderStatus.CANCELLED
        self.updated_at = Timestamp(now_utc())

    def reject(self, reason: str) -> None:
        """
        Reject an order.

        Args:
            reason: Rejection reason.
        """
        if self.is_terminal:
            raise InvalidOrderError(
                f"Cannot reject order in terminal state {self.status.name}",
                order_id=self.id,
            )
        self.status = OrderStatus.REJECTED
        self.updated_at = Timestamp(now_utc())

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Order):
            return NotImplemented
        return self.id == other.id

    def __hash__(self) -> int:
        return hash(self.id)
