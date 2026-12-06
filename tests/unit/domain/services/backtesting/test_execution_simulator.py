"""
Unit tests for Backtesting Execution Simulator Package:
- Slippage Models
- Spread Models
- Commission Models
- Level-2 Order Book Liquidity Engine
- Broker Rules & Margin Engine
- Swap / Overnight Financing Engine
- Trading Sessions
- News Events Engine (Interest Rate decisions, CPI, NFP, GDP releases)
"""

from datetime import datetime, timezone
from decimal import Decimal
import pytest

from alphaquant.domain.services.backtesting.execution import (
    ATRBasedSlippageModel,
    BrokerPosition,
    BrokerSimulator,
    BrokerSpecificCommissionModel,
    BrokerSpreadModel,
    CommissionEngine,
    DynamicSpreadModel,
    ExecutionSimulator,
    FillEngine,
    FixedCommissionModel,
    FixedSlippageModel,
    FixedSpreadModel,
    HistoricalSpreadModel,
    InterestRateDifferentialSwapModel,
    LiquidityAwareSlippageModel,
    MarginAccountState,
    MarketSession,
    NewsEvent,
    NewsEventEngine,
    NewsImpactLevel,
    NewsMicrostructureMultipliers,
    OrderBook,
    OrderBookFill,
    OrderBookLevel,
    OrderBookLiquidityModel,
    OrderSide,
    OrderType,
    PerLotCommissionModel,
    PercentageCommissionModel,
    SessionMicrostructureProfile,
    SimulatedFill,
    SimulatedOrder,
    StandardSwapEngine,
    SwapCalculationResult,
    SwapRate,
    TimeInForce,
    TradingSessionManager,
    VolatilityAdjustedSlippageModel,
)


def test_news_event_engine_impact_evaluator():
    """
    Test Sprint 10 News Events Engine:
    High-impact news events (FOMC Interest Rates, CPI, NFP, GDP):
    - Spread widens (5.5x)
    - Slippage increases (5.0x)
    - Liquidity drops (0.15x)
    """
    engine = NewsEventEngine()

    release_time = datetime(2025, 5, 7, 12, 30, tzinfo=timezone.utc)
    engine.register_news_event(
        NewsEvent(
            event_id="nfp_001",
            title="US Non-Farm Payrolls (NFP)",
            currency="USD",
            impact_level=NewsImpactLevel.CRITICAL,
            event_time=release_time,
            pre_event_window_minutes=15,
            post_event_window_minutes=30,
        )
    )

    # 1. Before news window (11:00 UTC) -> No news active
    ts_quiet = datetime(2025, 5, 7, 11, 0, tzinfo=timezone.utc)
    mults_quiet = engine.get_news_multipliers(ts_quiet, symbol="EUR/USD")
    assert mults_quiet.is_news_active is False
    assert mults_quiet.spread_multiplier == 1.0
    assert mults_quiet.liquidity_multiplier == 1.0

    # 2. During NFP release (12:30 UTC) -> Critical impact
    ts_news = datetime(2025, 5, 7, 12, 30, tzinfo=timezone.utc)
    mults_news = engine.get_news_multipliers(ts_news, symbol="EUR/USD")

    assert mults_news.is_news_active is True
    assert mults_news.max_impact_level == "CRITICAL"
    assert mults_news.spread_multiplier == 5.5      # Spread widens 5.5x
    assert mults_news.slippage_multiplier == 5.0    # Slippage increases 5.0x
    assert mults_news.liquidity_multiplier == 0.15   # Liquidity drops to 15% (85% withdrawal)


def test_trading_session_microstructure_evaluator():
    session_mgr = TradingSessionManager()

    sydney_ts = datetime(2025, 5, 6, 22, 0, tzinfo=timezone.utc)
    sydney_sessions = session_mgr.get_active_sessions(sydney_ts)
    sydney_prof = session_mgr.get_microstructure_profile(sydney_ts)

    assert MarketSession.SYDNEY in sydney_sessions
    assert sydney_prof.spread_multiplier == 1.8

    overlap_ts = datetime(2025, 5, 6, 14, 0, tzinfo=timezone.utc)
    overlap_sessions = session_mgr.get_active_sessions(overlap_ts)
    overlap_prof = session_mgr.get_microstructure_profile(overlap_ts)

    assert MarketSession.LONDON in overlap_sessions
    assert MarketSession.NEW_YORK in overlap_sessions
    assert overlap_prof.spread_multiplier == 0.6
    assert overlap_prof.volatility_multiplier == 1.8
    assert overlap_prof.liquidity_multiplier == 2.5
    assert overlap_prof.slippage_multiplier == 0.5


def test_swap_engine_long_short_and_triple_wednesday():
    engine = StandardSwapEngine()
    engine.register_swap_rate(SwapRate("EUR/USD", long_swap_pips=-0.65, short_swap_pips=0.15, pip_size=0.0001))

    tuesday_ts = datetime(2025, 5, 6, 22, 0, tzinfo=timezone.utc)
    res_tue_long = engine.calculate_swap("EUR/USD", is_long=True, quantity=100000.0, price=1.10000, timestamp=tuesday_ts)
    res_tue_short = engine.calculate_swap("EUR/USD", is_long=False, quantity=100000.0, price=1.10000, timestamp=tuesday_ts)

    assert res_tue_long.multiplier == 1.0
    assert res_tue_long.is_triple_day is False
    assert round(res_tue_long.swap_amount, 2) == -6.50
    assert round(res_tue_short.swap_amount, 2) == 1.50

    wednesday_ts = datetime(2025, 5, 7, 22, 0, tzinfo=timezone.utc)
    res_wed_long = engine.calculate_swap("EUR/USD", is_long=True, quantity=100000.0, price=1.10000, timestamp=wednesday_ts)

    assert res_wed_long.multiplier == 3.0
    assert res_wed_long.is_triple_day is True
    assert round(res_wed_long.swap_amount, 2) == -19.50


def test_broker_margin_rules_tracking():
    broker = BrokerSimulator(
        initial_balance=10000.0,
        max_leverage=10.0,
        margin_call_threshold_pct=100.0,
        stop_out_threshold_pct=50.0,
    )

    state0 = broker.get_account_state()
    assert state0.balance == 10000.0
    assert state0.used_margin == 0.0

    ok, msg = broker.open_position("pos_1", "EUR/USD", "BUY", quantity=500.0, price=100.0, leverage=10.0)
    assert ok is True

    state1 = broker.get_account_state()
    assert state1.used_margin == 5000.0
    assert state1.free_margin == 5000.0
    assert state1.margin_level_pct == 200.0


def test_order_book_multi_level_liquidity_matching():
    book = OrderBook()
    book.add_ask(price=1.10000, quantity=100000.0)
    book.add_ask(price=1.10010, quantity=80000.0)
    book.add_ask(price=1.10020, quantity=300000.0)
    book.add_ask(price=1.10030, quantity=100000.0)

    fills, total_filled, vwap_price, rem_qty = book.match_order(is_buy=True, requested_quantity=500000.0)

    assert len(fills) == 4
    assert total_filled == 500000.0
    assert rem_qty == 0.0
    assert round(vwap_price, 5) == 1.10015
