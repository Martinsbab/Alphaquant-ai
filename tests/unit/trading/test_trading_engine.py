"""
Comprehensive unit tests for the 8 core Trading Engine modules & 7-Stage Decision Intelligence Pipeline:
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
from alphaquant.trading.decision import (
    DecisionAction,
    DecisionEngine,
    ExecutionUrgency,
    ExposureContext,
    HTFTrendContext,
    MarketContext,
    NewsFilterContext,
    PredictionInput,
    RiskContext,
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


def test_decision_intelligence_7_stage_pipeline():
    """
    Test 7-Stage Decision Intelligence Pipeline:
    Prediction -> Confidence -> Market Regime -> HTF Trend -> News Filter -> Risk Filter -> Exposure -> Decision
    """
    engine = DecisionEngine(min_confidence_threshold=0.65)

    # 1. Low Confidence Prediction (Prob 0.55 < Threshold 0.65) -> Stage 1 Rejected
    pred_low = PredictionInput(symbol="EUR/USD", direction=1, probability=0.55)
    res_s1 = engine.process_prediction(pred_low)

    assert res_s1.confidence_passed is False
    assert res_s1.final_decision == DecisionAction.HOLD
    assert res_s1.rejection_stage == "Confidence Filter"

    # 2. Counter-Trend Regime (BUY during TRENDING_BEAR) -> Stage 2 Rejected
    pred_ok = PredictionInput(symbol="EUR/USD", direction=1, probability=0.73)
    mkt_bear = MarketContext(regime="TRENDING_BEAR")
    res_s2 = engine.process_prediction(pred_ok, market_context=mkt_bear)

    assert res_s2.regime_passed is False
    assert res_s2.final_decision == DecisionAction.HOLD
    assert res_s2.rejection_stage == "Market Regime Filter"

    # 3. HTF Trend Filter (BUY against HTF Downtrend) -> Stage 3 Rejected
    htf_down = HTFTrendContext(trend_direction=-1, timeframe="D1")
    res_s3 = engine.process_prediction(pred_ok, htf_context=htf_down)

    assert res_s3.htf_trend_passed is False
    assert res_s3.final_decision == DecisionAction.HOLD
    assert res_s3.rejection_stage == "HTF Trend Filter"

    # 4. News Filter (High-Impact FOMC / NFP Event) -> Stage 4 Rejected
    news_active = NewsFilterContext(is_news_active=True, event_title="FOMC Interest Rate Decision", impact_level="CRITICAL")
    res_s4 = engine.process_prediction(pred_ok, news_context=news_active)

    assert res_s4.news_filter_passed is False
    assert res_s4.final_decision == DecisionAction.HOLD
    assert res_s4.rejection_stage == "News Filter"

    # 5. Risk Filter (Drawdown limit reached) -> Stage 5 Rejected
    risk_limit = RiskContext(current_drawdown=0.25, max_drawdown_limit=0.20)
    res_s5 = engine.process_prediction(pred_ok, risk_context=risk_limit)

    assert res_s5.risk_filter_passed is False
    assert res_s5.final_decision == DecisionAction.CLOSE_ALL
    assert res_s5.rejection_stage == "Risk Filter"

    # 6. Portfolio Exposure Filter (Gross exposure 100% full) -> Stage 6 Rejected
    exp_full = ExposureContext(current_gross_exposure_pct=105.0, max_gross_exposure_pct=100.0)
    res_s6 = engine.process_prediction(pred_ok, exposure_context=exp_full)

    assert res_s6.exposure_filter_passed is False
    assert res_s6.final_decision == DecisionAction.HOLD
    assert res_s6.rejection_stage == "Portfolio Exposure Filter"

    # 7. All 6 Filters Passed -> Stage 7 Decision Approved (BUY EUR/USD)
    res_approved = engine.process_prediction(pred_ok)

    assert res_approved.confidence_passed is True
    assert res_approved.regime_passed is True
    assert res_approved.htf_trend_passed is True
    assert res_approved.news_filter_passed is True
    assert res_approved.risk_filter_passed is True
    assert res_approved.exposure_filter_passed is True
    assert res_approved.final_decision == DecisionAction.BUY
    assert res_approved.target_size > 0.0
    assert res_approved.urgency in (ExecutionUrgency.HIGH, ExecutionUrgency.MEDIUM)
    assert res_approved.rejection_stage is None


def test_signal_generator(sample_asset):
    strategy_id = StrategyId("strat-123")
    gen = SignalGenerator()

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

    df = pd.DataFrame({"close": [150.0, 152.0], "rsi": [25.0, 22.0]})
    signals = gen.generate_signals(strategy_id, {Symbol("AAPL"): df})

    assert len(signals) == 1
    assert signals[0].symbol == Symbol("AAPL")
    assert signals[0].direction == SignalDirection.LONG


def test_trade_validator(sample_portfolio, sample_asset):
    validator = TradeValidator()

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

    invalid_order = Order(
        portfolio_id=sample_portfolio.id,
        symbol=sample_asset.symbol,
        side=OrderSide.BUY,
        order_type=OrderType.MARKET,
        quantity=Decimal("0.1"),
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

    def long_cond(df: pd.DataFrame):
        return df["rsi"] < 30

    rule = TechnicalSignalRule("RSI_Buy", long_cond, lambda df: False)
    engine.signal_generator.register_rule(strategy_id, rule)

    submitted = await engine.process_market_data({Symbol("AAPL"): df}, strategy_id)
    assert len(submitted) > 0

    await engine.stop()
    assert engine.is_running is False
