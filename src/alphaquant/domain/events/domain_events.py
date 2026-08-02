"""
AlphaQuant AI - Domain Events

Immutable event objects representing state changes and business facts in the domain.
"""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Any, Optional
from uuid import UUID

from pydantic import BaseModel, Field

from alphaquant.shared.kernel.utils import generate_id, generate_correlation_id, now_utc


class DomainEvent(BaseModel):
    """Base domain event object."""

    event_id: UUID = Field(default_factory=generate_id, description="Unique event identifier")
    occurred_at: datetime = Field(default_factory=now_utc, description="Event creation timestamp")
    correlation_id: str = Field(default_factory=generate_correlation_id, description="Tracing correlation ID")
    event_type: str = Field(..., description="Type name of the domain event")

    model_config = {
        "frozen": True,
        "arbitrary_types_allowed": True,
    }


class OrderCreatedEvent(DomainEvent):
    """Emitted when a new order is created in the domain."""

    order_id: UUID = Field(..., description="Order identifier")
    portfolio_id: UUID = Field(..., description="Associated portfolio ID")
    symbol: str = Field(..., description="Asset symbol")
    side: str = Field(..., description="Order side (buy/sell)")
    order_type: str = Field(..., description="Order type (market/limit/stop/etc)")
    quantity: Decimal = Field(..., description="Target order quantity")
    price: Optional[Decimal] = Field(default=None, description="Limit price if applicable")
    event_type: str = Field(default="OrderCreated", description="Event type discriminator")


class OrderSubmittedEvent(DomainEvent):
    """Emitted when an order is submitted to an exchange or broker."""

    order_id: UUID = Field(..., description="Order identifier")
    symbol: str = Field(..., description="Asset symbol")
    exchange: str = Field(..., description="Target exchange")
    event_type: str = Field(default="OrderSubmitted", description="Event type discriminator")


class OrderFilledEvent(DomainEvent):
    """Emitted when an order is partially or fully filled."""

    order_id: UUID = Field(..., description="Order identifier")
    trade_id: UUID = Field(..., description="Execution trade identifier")
    symbol: str = Field(..., description="Asset symbol")
    side: str = Field(..., description="Trade side")
    filled_quantity: Decimal = Field(..., description="Quantity filled in this execution")
    fill_price: Decimal = Field(..., description="Execution price")
    commission: Decimal = Field(default=Decimal("0"), description="Execution commission fee")
    is_fully_filled: bool = Field(default=True, description="True if order is completely filled")
    event_type: str = Field(default="OrderFilled", description="Event type discriminator")


class OrderCancelledEvent(DomainEvent):
    """Emitted when an active order is cancelled."""

    order_id: UUID = Field(..., description="Order identifier")
    symbol: str = Field(..., description="Asset symbol")
    reason: str = Field(default="User requested", description="Cancellation reason")
    event_type: str = Field(default="OrderCancelled", description="Event type discriminator")


class OrderRejectedEvent(DomainEvent):
    """Emitted when an order is rejected by broker or risk manager."""

    order_id: UUID = Field(..., description="Order identifier")
    symbol: str = Field(..., description="Asset symbol")
    reason: str = Field(..., description="Rejection reason")
    event_type: str = Field(default="OrderRejected", description="Event type discriminator")


class PositionOpenedEvent(DomainEvent):
    """Emitted when a new position is established in a portfolio."""

    position_id: UUID = Field(..., description="Position identifier")
    portfolio_id: UUID = Field(..., description="Portfolio identifier")
    symbol: str = Field(..., description="Asset symbol")
    side: str = Field(..., description="Position side (long/short)")
    quantity: Decimal = Field(..., description="Initial position size")
    entry_price: Decimal = Field(..., description="Average entry price")
    event_type: str = Field(default="PositionOpened", description="Event type discriminator")


class PositionUpdatedEvent(DomainEvent):
    """Emitted when an existing position size or price is updated."""

    position_id: UUID = Field(..., description="Position identifier")
    portfolio_id: UUID = Field(..., description="Portfolio identifier")
    symbol: str = Field(..., description="Asset symbol")
    quantity: Decimal = Field(..., description="Updated quantity")
    current_price: Decimal = Field(..., description="Current mark price")
    unrealized_pnl: Decimal = Field(..., description="Updated unrealized PnL")
    event_type: str = Field(default="PositionUpdated", description="Event type discriminator")


class PositionClosedEvent(DomainEvent):
    """Emitted when a position is completely liquidated or closed."""

    position_id: UUID = Field(..., description="Position identifier")
    portfolio_id: UUID = Field(..., description="Portfolio identifier")
    symbol: str = Field(..., description="Asset symbol")
    exit_price: Decimal = Field(..., description="Final exit execution price")
    realized_pnl: Decimal = Field(..., description="Realized PnL from position")
    event_type: str = Field(default="PositionClosed", description="Event type discriminator")


class SignalGeneratedEvent(DomainEvent):
    """Emitted when a quantitative strategy generates a trading signal."""

    signal_id: UUID = Field(..., description="Signal identifier")
    strategy_id: UUID = Field(..., description="Strategy identifier")
    symbol: str = Field(..., description="Asset symbol")
    direction: str = Field(..., description="Signal direction (long/short/flat)")
    strength: str = Field(..., description="Signal strength classification")
    target_weight: Optional[Decimal] = Field(default=None, description="Optional target portfolio weight")
    price: Optional[Decimal] = Field(default=None, description="Price at signal creation")
    event_type: str = Field(default="SignalGenerated", description="Event type discriminator")


class PortfolioRebalancedEvent(DomainEvent):
    """Emitted when portfolio target allocations are updated and rebalanced."""

    portfolio_id: UUID = Field(..., description="Portfolio identifier")
    target_allocations: dict[str, float] = Field(..., description="Symbol target weight mapping")
    total_portfolio_value: Decimal = Field(..., description="Total equity at rebalance")
    event_type: str = Field(default="PortfolioRebalanced", description="Event type discriminator")


class RiskLimitExceededEvent(DomainEvent):
    """Emitted when a risk rule threshold is breached."""

    portfolio_id: UUID = Field(..., description="Portfolio identifier")
    limit_name: str = Field(..., description="Breached limit identifier")
    current_value: float = Field(..., description="Observed value")
    limit_value: float = Field(..., description="Threshold limit value")
    severity: str = Field(default="WARNING", description="Breach severity level (INFO/WARNING/CRITICAL)")
    event_type: str = Field(default="RiskLimitExceeded", description="Event type discriminator")


__all__ = [
    "DomainEvent",
    "OrderCreatedEvent",
    "OrderSubmittedEvent",
    "OrderFilledEvent",
    "OrderCancelledEvent",
    "OrderRejectedEvent",
    "PositionOpenedEvent",
    "PositionUpdatedEvent",
    "PositionClosedEvent",
    "SignalGeneratedEvent",
    "PortfolioRebalancedEvent",
    "RiskLimitExceededEvent",
]
