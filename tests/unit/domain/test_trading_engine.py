"""
Unit tests for modular Trading Engine:
Broker Interface, Signal Generator, Trade Validator, Portfolio Manager, Execution Engine, Risk Controls, Paper Trading, and Live Trading.
"""

from decimal import Decimal
import pytest

from alphaquant.domain.entities.order import Order
from alphaquant.domain.services.trading import (
    LiveExecutionEngine,
    LivePortfolioManager,
    LiveTradingEngine,
    PaperTradingEngine,
    RealTimeRiskControls,
    SignalGenerator,
    SimulatedPaperBroker,
    TradeValidator,
)
from alphaquant.shared.kernel.types import OrderSide, OrderStatus, OrderType, SignalType


@pytest.mark.asyncio(loop_scope="function")
class TestTradingEngineFramework:
    async def test_simulated_paper_broker(self) -> None:
        broker = SimulatedPaperBroker(initial_balance=Decimal("100000.00"))
        assert await broker.connect() is True

        order = Order("p1", "AAPL", OrderSide.BUY, OrderType.MARKET, Decimal("10"), price=Decimal("150.00"))
        exec_order = await broker.submit_order(order)

        assert exec_order.status == OrderStatus.FILLED
        assert broker.balance == Decimal("98500.00")

        positions = await broker.get_positions()
        assert "AAPL" in positions
        assert positions["AAPL"].quantity == Decimal("10")

        await broker.disconnect()

    def test_signal_generator_and_validator(self) -> None:
        gen = SignalGenerator()
        val = TradeValidator()

        signal = gen.generate_signal("NVDA", SignalType.BUY, strength=Decimal("0.85"), target_price=Decimal("120.00"))
        is_ok, reason = val.validate_signal(signal)
        assert is_ok is True

        hold_signal = gen.generate_signal("NVDA", SignalType.HOLD)
        is_ok, reason = val.validate_signal(hold_signal)
        assert is_ok is False

    def test_portfolio_manager_and_risk_controls(self) -> None:
        pm = LivePortfolioManager(initial_cash=Decimal("100000.00"))
        rc = RealTimeRiskControls(max_position_size_pct=Decimal("0.20"))

        valid_order = Order("p1", "TSLA", OrderSide.BUY, OrderType.MARKET, Decimal("50"), price=Decimal("200.00"))
        is_ok, reason = rc.check_pre_trade_risk(valid_order, pm)
        assert is_ok is True

        rc.trip_circuit_breaker("Emergency Halt Test")
        is_ok, reason = rc.check_pre_trade_risk(valid_order, pm)
        assert is_ok is False
        assert "circuit breaker" in reason

        rc.reset_circuit_breaker()
        assert rc.circuit_breaker_tripped is False

    async def test_paper_trading_engine(self) -> None:
        engine = PaperTradingEngine(initial_capital=Decimal("100000.00"))
        await engine.initialize()

        bar = {"open": 150.0, "high": 155.0, "low": 149.0, "close": 152.0}
        executed = await engine.process_market_bar("AAPL", bar, signal_type=SignalType.BUY, quantity=Decimal("10"))

        assert executed is not None
        assert executed.status == OrderStatus.FILLED

        await engine.shutdown()

    async def test_live_trading_engine(self) -> None:
        broker = SimulatedPaperBroker(initial_balance=Decimal("100000.00"))
        engine = LiveTradingEngine(broker=broker)

        assert await engine.start() is True

        order = await engine.execute_trade_signal(
            symbol="MSFT",
            signal_type=SignalType.BUY,
            quantity=Decimal("20"),
            price=Decimal("300.00"),
        )

        assert order is not None
        assert order.status == OrderStatus.FILLED

        await engine.stop()
