"""
Unit tests for AlphaQuant AI domain events.
"""

from decimal import Decimal
from uuid import uuid4

from alphaquant.domain.events.domain_events import (
    OrderCreatedEvent,
    OrderFilledEvent,
    PositionOpenedEvent,
    SignalGeneratedEvent,
)


class TestDomainEvents:
    """Unit tests verifying serialization and structure of domain events."""

    def test_order_created_event(self) -> None:
        order_id = uuid4()
        portfolio_id = uuid4()
        event = OrderCreatedEvent(
            order_id=order_id,
            portfolio_id=portfolio_id,
            symbol="AAPL",
            side="BUY",
            order_type="LIMIT",
            quantity=Decimal("100"),
            price=Decimal("150.00"),
        )
        assert event.event_type == "OrderCreated"
        assert event.symbol == "AAPL"
        assert event.order_id == order_id
        assert event.occurred_at is not None

    def test_order_filled_event(self) -> None:
        order_id = uuid4()
        trade_id = uuid4()
        event = OrderFilledEvent(
            order_id=order_id,
            trade_id=trade_id,
            symbol="AAPL",
            side="BUY",
            filled_quantity=Decimal("100"),
            fill_price=Decimal("149.80"),
            commission=Decimal("2.50"),
        )
        assert event.event_type == "OrderFilled"
        assert event.fill_price == Decimal("149.80")

    def test_signal_generated_event(self) -> None:
        signal_id = uuid4()
        strategy_id = uuid4()
        event = SignalGeneratedEvent(
            signal_id=signal_id,
            strategy_id=strategy_id,
            symbol="MSFT",
            direction="LONG",
            strength="STRONG",
            target_weight=Decimal("0.15"),
        )
        assert event.event_type == "SignalGenerated"
        assert event.direction == "LONG"
        assert event.target_weight == Decimal("0.15")
