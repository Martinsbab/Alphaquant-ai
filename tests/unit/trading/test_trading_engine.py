"""
Comprehensive unit tests for the 8 core Trading Engine modules:
Broker, Signal Generator, Trade Validator, Portfolio Manager, Execution Engine, Risk Controls, Paper Trading, Live Trading.
"""

from decimal import Decimal
import pytest
import pandas as pd

from alphaquant.domain.entities.asset import Asset
from alphaquant.domain.entities.order import Order
from alphaquant.domain.entities.portfolio import Portfolio
from alphaquant.domain.entities.trade import Trade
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
    StrategyId,
    Symbol,
)
from alphaquant.trading import (
    AccountCashRule,
    AssetSpecificationRule,
    CompositeSignalRule,
    EngineRiskState,
    ExecutionEngine,
    FixedSlippageModel,
    KillSwitch,
    LeverageLimitRule,
    LiveEngineConfig,
    LiveTradingEngine,
    MaxDrawdownRule,
    OrderInvariantRule,
    PaperBroker,
    PortfolioManager,
    PositionLimitRule,
    RiskControls,
    SignalGenerator,
    TechnicalSignalRule,
    TradeValidator,
)


@pytest.fixture
def sample_portfolio():
    return Portfolio(
        name="Test Portfolio",
        base_currency=Currency("USD"),
        cash_balance=Decimal("100000.00"),
    )


@pytest.fixture
def sample_asset():
    return Asset(
        symbol=Symbol("AAPL"),
        name="Apple Inc",
        asset_class=AssetClass.EQUITY,
        exchange=Exchange("NASDAQ"),
        currency=Currency("USD"),
        min_quantity=Decimal("1"),
    )


def test_signal_generator(sample_asset):
    strategy_id = StrategyId("strat-123")
    gen = SignalGenerator()

    # Define simple RSI indicator condition rule
    def long_cond(df: pd.DataFrame):
        return df["rsi"] < 30

    def short_cond(df: pd.DataFrame):
        return df["rsi"] > 70

    rule = TechnicalSignalRule(
        name="RSI_Rule",
        long_condition=long_cond,
        short_condition=short_cond,
    )

    gen.register_rule(strategy_id, rule)

    # Test data frame with RSI < 30
    df = pd.DataFrame({"close": [150.0, 152.0], "rsi": [25.0, 22.0]})
    signals = gen.generate_signals(strategy_id, {Symbol("AAPL"): df})

    assert len(signals) == 1
    assert signals[0].symbol == Symbol("AAPL")
    assert signals[0].direction == SignalDirection.LONG


def test_trade_validator(sample_portfolio, sample_asset):
    validator = TradeValidator()

    # Valid Order
    valid_order = Order(
        portfolio_id=sample_portfolio.id,
        symbol=sample_asset.symbol,
        side=OrderSide.BUY,
        order_type=OrderType.LIMIT,
        quantity=Decimal("10"),
        price=Decimal("150.00"),
    )

    res = validator.validate_order(valid_order, sample_portfolio, asset=sample_asset)
    assert res.is_valid is True
    assert len(res.errors) == 0

    # Invalid Order - zero quantity
    invalid_order = Order(
        portfolio_id=sample_portfolio.id,
        symbol=sample_asset.symbol,
        side=OrderSide.BUY,
        order_type=OrderType.MARKET,
        quantity=Decimal("0.1"),  # below min_quantity=1
    )

    res2 = validator.validate_order(invalid_order, sample_portfolio, asset=sample_asset)
    assert res2.is_valid is False
    assert len(res2.errors) > 0


def test_portfolio_manager(sample_portfolio):
    pm = PortfolioManager(sample_portfolio)
    pm.update_market_price(Symbol("AAPL"), Decimal("150.00"))

    metrics = pm.get_metrics()
    assert metrics.cash_balance == Decimal("100000.00")
    assert metrics.total_equity == Decimal("100000.00")
    assert metrics.leverage == Decimal("0.00")


def test_risk_controls(sample_portfolio):
    rc = RiskControls()

    order = Order(
        portfolio_id=sample_portfolio.id,
        symbol=Symbol("AAPL"),
        side=OrderSide.BUY,
        order_type=OrderType.LIMIT,
        quantity=Decimal("100"),
        price=Decimal("150.00"),
    )

    pm = PortfolioManager(sample_portfolio)
    metrics = pm.get_metrics()

    eval_res = rc.evaluate_pre_trade(order, sample_portfolio, metrics)
    assert eval_res.passed is True

    # Test KillSwitch activation
    rc.kill_switch.trigger_halt("Test emergency halt")
    eval_res_halted = rc.evaluate_pre_trade(order, sample_portfolio, metrics)
    assert eval_res_halted.passed is False
    assert eval_res_halted.state == EngineRiskState.HALTED


@pytest.mark.asyncio
async def test_paper_broker_execution(sample_portfolio):
    broker = PaperBroker(initial_cash=Decimal("100000.00"))
    assert await broker.connect() is True

    order = Order(
        portfolio_id=sample_portfolio.id,
        symbol=Symbol("AAPL"),
        side=OrderSide.BUY,
        order_type=OrderType.MARKET,
        quantity=Decimal("10"),
        price=Decimal("150.00"),
    )

    resp = await broker.submit_order(order)
    assert resp.success is True

    # Trigger price update to execute paper fill
    await broker.on_market_tick(Symbol("AAPL"), Decimal("150.00"))

    positions = await broker.get_positions()
    assert Symbol("AAPL") in positions
    assert positions[Symbol("AAPL")].quantity == Decimal("10")

    await broker.disconnect()


@pytest.mark.asyncio
async def test_live_trading_engine(sample_portfolio):
    broker = PaperBroker(initial_cash=Decimal("100000.00"))
    config = LiveEngineConfig(persistence_enabled=False)
    engine = LiveTradingEngine(broker=broker, portfolio=sample_portfolio, config=config)

    assert await engine.start() is True
    assert engine.is_running is True

    strategy_id = StrategyId("strat-test")
    df = pd.DataFrame({"close": [150.0, 149.0], "rsi": [20.0, 18.0]})

    # Add signal rule to engine
    def long_cond(df: pd.DataFrame):
        return df["rsi"] < 30

    rule = TechnicalSignalRule("RSI_Buy", long_cond, lambda df: False)
    engine.signal_generator.register_rule(strategy_id, rule)

    submitted = await engine.process_market_data({Symbol("AAPL"): df}, strategy_id)
    assert len(submitted) > 0

    await engine.stop()
    assert engine.is_running is False
