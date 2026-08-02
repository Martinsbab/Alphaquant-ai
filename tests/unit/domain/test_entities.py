"""
Unit tests for AlphaQuant AI domain entities (Asset, Order, Trade, Position, Portfolio, Signal, Strategy).
"""

from decimal import Decimal
import pytest

from alphaquant.domain.entities.asset import Asset
from alphaquant.domain.entities.order import Order
from alphaquant.domain.entities.portfolio import Portfolio
from alphaquant.domain.entities.position import Position
from alphaquant.domain.entities.signal import Signal
from alphaquant.domain.entities.strategy import Strategy
from alphaquant.domain.entities.trade import Trade
from alphaquant.domain.exceptions.domain_exceptions import (
    InsufficientFundsError,
    InvalidOrderError,
)
from alphaquant.shared.kernel.types import (
    AssetClass,
    Currency,
    Exchange,
    Money,
    OrderSide,
    OrderStatus,
    OrderType,
    PortfolioId,
    SignalDirection,
    SignalStrength,
    Symbol,
)
from alphaquant.shared.kernel.utils import generate_id


class TestAssetEntity:
    """Tests for Asset domain entity."""

    def test_asset_creation_and_validation(self) -> None:
        asset = Asset(
            symbol=Symbol("AAPL"),
            name="Apple Inc.",
            asset_class=AssetClass.EQUITY,
            exchange=Exchange("NASDAQ"),
            tick_size=Decimal("0.01"),
            lot_size=Decimal("1"),
        )
        assert asset.symbol == "AAPL"
        assert asset.is_active is True
        assert asset.validate_price(Decimal("150.005")) == Decimal("150.01")
        assert asset.validate_quantity(Decimal("10.2")) == Decimal("10")

    def test_asset_invalid_price(self) -> None:
        asset = Asset(
            symbol=Symbol("AAPL"),
            name="Apple Inc.",
            asset_class=AssetClass.EQUITY,
            exchange=Exchange("NASDAQ"),
        )
        with pytest.raises(InvalidOrderError):
            asset.validate_price(Decimal("-5.00"))


class TestOrderEntity:
    """Tests for Order aggregate root entity."""

    def test_order_lifecycle(self) -> None:
        portfolio_id = PortfolioId(generate_id())
        order = Order(
            portfolio_id=portfolio_id,
            symbol=Symbol("AAPL"),
            side=OrderSide.BUY,
            order_type=OrderType.LIMIT,
            quantity=Decimal("100"),
            price=Decimal("150.00"),
        )
        assert order.status == OrderStatus.PENDING
        assert order.remaining_quantity == Decimal("100")

        order.submit()
        assert order.status == OrderStatus.SUBMITTED

        trade = order.apply_fill(fill_quantity=Decimal("50"), fill_price=Decimal("149.50"))
        assert order.status == OrderStatus.PARTIALLY_FILLED
        assert order.filled_quantity == Decimal("50")
        assert order.remaining_quantity == Decimal("50")
        assert order.average_fill_price == Decimal("149.50")
        assert len(order.trades) == 1
        assert trade.quantity == Decimal("50")

        order.apply_fill(fill_quantity=Decimal("50"), fill_price=Decimal("150.50"))
        assert order.status == OrderStatus.FILLED
        assert order.filled_quantity == Decimal("100")
        assert order.average_fill_price == Decimal("150.00")

    def test_order_invalid_creation(self) -> None:
        portfolio_id = PortfolioId(generate_id())
        with pytest.raises(InvalidOrderError):
            Order(
                portfolio_id=portfolio_id,
                symbol=Symbol("AAPL"),
                side=OrderSide.BUY,
                order_type=OrderType.LIMIT,
                quantity=Decimal("0"),
                price=Decimal("150.00"),
            )

        with pytest.raises(InvalidOrderError):
            Order(
                portfolio_id=portfolio_id,
                symbol=Symbol("AAPL"),
                side=OrderSide.BUY,
                order_type=OrderType.LIMIT,
                quantity=Decimal("100"),
                price=None,
            )


class TestPositionEntity:
    """Tests for Position domain entity."""

    def test_position_unrealized_pnl(self) -> None:
        portfolio_id = PortfolioId(generate_id())
        pos = Position(
            portfolio_id=portfolio_id,
            symbol=Symbol("AAPL"),
            quantity=Decimal("10"),
            average_entry_price=Decimal("100.00"),
            current_price=Decimal("110.00"),
        )
        assert pos.is_long is True
        assert pos.unrealized_pnl == Money(amount=Decimal("100.00"), currency=Currency("USD"))

        pos.update_price(Decimal("90.00"))
        assert pos.unrealized_pnl == Money(amount=Decimal("-100.00"), currency=Currency("USD"))

    def test_position_increase_and_decrease(self) -> None:
        portfolio_id = PortfolioId(generate_id())
        pos = Position(
            portfolio_id=portfolio_id,
            symbol=Symbol("AAPL"),
            quantity=Decimal("10"),
            average_entry_price=Decimal("100.00"),
            current_price=Decimal("100.00"),
        )
        pos.increase(quantity=Decimal("10"), price=Decimal("120.00"))
        assert pos.quantity == Decimal("20")
        assert pos.average_entry_price == Decimal("110.00")

        realized = pos.decrease(quantity=Decimal("10"), price=Decimal("130.00"))
        assert pos.quantity == Decimal("10")
        assert realized == Money(amount=Decimal("200.00"), currency=Currency("USD"))


class TestPortfolioEntity:
    """Tests for Portfolio aggregate root entity."""

    def test_portfolio_cash_ops_and_execution(self) -> None:
        portfolio = Portfolio(
            name="Test Portfolio",
            cash_balance=Decimal("10000.00"),
        )
        assert portfolio.total_equity == Money(amount=Decimal("10000.00"), currency=Currency("USD"))

        portfolio.apply_execution(
            symbol=Symbol("AAPL"),
            side=OrderSide.BUY,
            quantity=Decimal("10"),
            price=Decimal("150.00"),
        )
        assert portfolio.cash_balance == Decimal("8500.00")
        assert portfolio.get_position(Symbol("AAPL")).quantity == Decimal("10")
        assert portfolio.total_equity == Money(amount=Decimal("10000.00"), currency=Currency("USD"))

        portfolio.update_market_price(Symbol("AAPL"), Decimal("160.00"))
        assert portfolio.total_equity == Money(amount=Decimal("10100.00"), currency=Currency("USD"))

    def test_portfolio_insufficient_cash(self) -> None:
        portfolio = Portfolio(
            name="Test Portfolio",
            cash_balance=Decimal("1000.00"),
        )
        with pytest.raises(InsufficientFundsError):
            portfolio.apply_execution(
                symbol=Symbol("AAPL"),
                side=OrderSide.BUY,
                quantity=Decimal("10"),
                price=Decimal("150.00"),
            )


class TestSignalAndStrategyEntities:
    """Tests for Signal and Strategy domain entities."""

    def test_signal_creation(self) -> None:
        strat = Strategy(name="Momentum Alpha", description="Momentum factor strategy")
        signal = Signal(
            strategy_id=strat.id,
            symbol=Symbol("AAPL"),
            direction=SignalDirection.LONG,
            strength=SignalStrength.STRONG,
            target_weight=Decimal("0.10"),
        )
        assert signal.symbol == "AAPL"
        assert signal.direction == SignalDirection.LONG
        assert signal.is_expired() is False

    def test_strategy_parameter_updates(self) -> None:
        strat = Strategy(name="Mean Reversion", description="RSI mean reversion")
        assert strat.is_active is True
        strat.update_parameters({"lookback": 14, "threshold": 30})
        assert strat.parameters["lookback"] == 14
        strat.deactivate()
        assert strat.is_active is False
