from typing import List
"""
AlphaQuant AI - Integration Workflow 1: Complete Trade Lifecycle (Scenarios 1-10)

Validates end-to-end signal processing, risk checks, order submission, execution fill processing,
and portfolio accounting.
"""

from decimal import Decimal
import pytest
import pandas as pd

from alphaquant.domain.entities.order import Order
from alphaquant.domain.entities.portfolio import Portfolio
from alphaquant.domain.entities.position import Position
from alphaquant.domain.entities.signal import Signal
from alphaquant.domain.services.backtesting.execution_simulator import ExecutionSimulator
from alphaquant.domain.services.backtesting.position_sizer import PositionSizer, SizingModel
from alphaquant.domain.services.backtesting.risk_manager import BacktestRiskManager
from alphaquant.shared.kernel.types import (
    Currency,
    Money,
    OrderSide,
    OrderStatus,
    OrderType,
    SignalDirection,
    SignalId,
    SignalType,
    StrategyId,
    Symbol,
    Timestamp,
    now_utc,
)
from alphaquant.trading.broker.adapters.oanda import OandaBrokerAdapter
from alphaquant.trading.broker.base import ExecutionReport


# Scenario 1: Market Data to Bullish Signal Generation
def test_scenario_01_signal_generation_from_data(realistic_forex_data):
    df = realistic_forex_data
    assert not df.empty
    assert len(df) == 500

    # Signal generation logic: EMA 10 > EMA 30 crossover
    df["ema_10"] = df["close"].ewm(span=10).mean()
    df["ema_30"] = df["close"].ewm(span=30).mean()

    latest_bar = df.iloc[-1]
    is_bullish = latest_bar["ema_10"] > latest_bar["ema_30"]

    signal = Signal.create(
        strategy_id=StrategyId("STRAT_EMA_CROSS"),
        symbol=Symbol("EURUSD"),
        direction=SignalDirection.BUY if is_bullish else SignalDirection.FLAT,
        signal_type=SignalType.ENTRY,
        raw_score=0.85,
    )

    assert signal.symbol == Symbol("EURUSD")
    assert signal.direction in (SignalDirection.BUY, SignalDirection.FLAT)


# Scenario 2: Position Sizing under Capital Constraints
def test_scenario_02_position_sizing(sample_portfolio):
    sizer = PositionSizer(model=SizingModel.FIXED_PERCENTAGE, fixed_percentage=0.10)
    sizing_result = sizer.calculate_position_size(
        portfolio=sample_portfolio,
        symbol=Symbol("EURUSD"),
        signal_direction=SignalDirection.BUY,
        current_price=Decimal("1.0850"),
        stop_loss_price=Decimal("1.0800"),
    )

    assert sizing_result.quantity > Decimal("0")
    assert sizing_result.allocated_capital.amount <= sample_portfolio.cash_balance.amount


# Scenario 3: Pre-Trade Risk Engine Validation (Pass)
def test_scenario_03_risk_check_passed(sample_portfolio):
    risk_mgr = BacktestRiskManager(max_position_size_pct=0.20, max_portfolio_leverage=3.0)
    approved = risk_mgr.validate_pre_trade(
        portfolio=sample_portfolio,
        symbol=Symbol("EURUSD"),
        order_side=OrderSide.BUY,
        proposed_quantity=Decimal("10000"),
        price=Decimal("1.0850"),
    )

    assert approved is True


# Scenario 4: Pre-Trade Risk Engine Rejection (Excessive Leverage)
def test_scenario_04_risk_check_rejected_leverage(sample_portfolio):
    risk_mgr = BacktestRiskManager(max_position_size_pct=0.20, max_portfolio_leverage=1.0)
    # Propose excessive position size (exceeding equity)
    approved = risk_mgr.validate_pre_trade(
        portfolio=sample_portfolio,
        symbol=Symbol("EURUSD"),
        order_side=OrderSide.BUY,
        proposed_quantity=Decimal("500000"),
        price=Decimal("1.0850"),
    )

    assert approved is False


# Scenario 5: Order Creation from Approved Signal
def test_scenario_05_order_creation():
    order = Order.create_market_order(
        symbol=Symbol("EURUSD"),
        side=OrderSide.BUY,
        quantity=Decimal("10000"),
        strategy_id=StrategyId("STRAT_EMA_CROSS"),
        signal_id=SignalId("SIG_01"),
    )

    assert order.symbol == Symbol("EURUSD")
    assert order.side == OrderSide.BUY
    assert order.status == OrderStatus.CREATED


# Scenario 6: Real Broker Submission (OANDA Adapter)
@pytest.mark.asyncio
async def test_scenario_06_broker_submission(oanda_adapter):
    await oanda_adapter.connect()
    order = Order.create_market_order(
        symbol=Symbol("EURUSD"),
        side=OrderSide.BUY,
        quantity=Decimal("10000"),
        strategy_id=StrategyId("STRAT_01"),
        signal_id=SignalId("SIG_01"),
    )

    response = await oanda_adapter.submit_order(order)
    assert response.success is True
    assert response.status == OrderStatus.SUBMITTED
    await oanda_adapter.disconnect()


# Scenario 7: Execution Simulation (Slippage & Fill Pricing)
def test_scenario_07_execution_simulation():
    sim = ExecutionSimulator(slippage_model="linear", base_slippage_bps=0.5)
    fill_price = sim.calculate_fill_price(
        side=OrderSide.BUY,
        base_price=Decimal("1.0850"),
        volume=Decimal("10000"),
    )

    assert fill_price >= Decimal("1.0850") # Buy fill price higher due to slippage


# Scenario 8: Execution Report Dispatch & Callback Subscriber
@pytest.mark.asyncio
async def test_scenario_08_execution_report_callback(oanda_adapter):
    await oanda_adapter.connect()

    received_reports: List[ExecutionReport] = []

    async def on_fill(report: ExecutionReport):
        received_reports.append(report)

    oanda_adapter.register_execution_callback(on_fill)

    order = Order.create_market_order(
        symbol=Symbol("EURUSD"),
        side=OrderSide.BUY,
        quantity=Decimal("10000"),
        strategy_id=StrategyId("STRAT_01"),
        signal_id=SignalId("SIG_01"),
    )
    await oanda_adapter.submit_order(order)

    assert len(received_reports) == 1
    assert received_reports[0].symbol == Symbol("EURUSD")
    assert received_reports[0].status == OrderStatus.FILLED
    await oanda_adapter.disconnect()


# Scenario 9: Portfolio Position Open & Margin Deduction
def test_scenario_09_portfolio_position_open(sample_portfolio):
    initial_cash = sample_portfolio.cash_balance.amount

    position = Position.open_position(
        position_id="POS_EURUSD_01",
        portfolio_id=sample_portfolio.id,
        symbol=Symbol("EURUSD"),
        side=OrderSide.BUY,
        entry_price=Money(amount=Decimal("1.0850"), currency=Currency("USD")),
        quantity=Decimal("10000"),
    )

    sample_portfolio.apply_position_open(position)
    assert len(sample_portfolio.open_positions) == 1
    assert sample_portfolio.total_equity.amount == initial_cash


# Scenario 10: Mark-to-Market PnL Accounting & Position Exit
def test_scenario_10_portfolio_position_exit(sample_portfolio):
    position = Position.open_position(
        position_id="POS_EURUSD_01",
        portfolio_id=sample_portfolio.id,
        symbol=Symbol("EURUSD"),
        side=OrderSide.BUY,
        entry_price=Money(amount=Decimal("1.0850"), currency=Currency("USD")),
        quantity=Decimal("10000"),
    )
    sample_portfolio.apply_position_open(position)

    # Mark to market at higher price
    position.update_mark_price(Money(amount=Decimal("1.0900"), currency=Currency("USD")))
    assert position.unrealized_pnl.amount > Decimal("0")

    # Close position
    realized = position.close_position(Money(amount=Decimal("1.0900"), currency=Currency("USD")))
    assert realized.amount == Decimal("50.00") # (1.0900 - 1.0850) * 10000
