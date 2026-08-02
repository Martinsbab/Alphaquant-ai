"""
Unit tests for Trading Decision Engine Pipeline module.
"""

import time
import pytest
import pandas as pd
import numpy as np

from alphaquant.trading.decision import (
    AggregatedSignal,
    ConfidenceScore,
    ConfidenceScorer,
    ConflictResolver,
    DecisionAction,
    DecisionEngine,
    ExecutionDecision,
    ExecutionUrgency,
    MarketContext,
    MarketContextEvaluator,
    ResolvedConflict,
    RiskContext,
    RiskContextEvaluator,
    SignalAggregator,
    SignalInput,
)


@pytest.fixture
def sample_signals():
    now = time.time()
    s1 = SignalInput(
        signal_id="sig_1",
        symbol="BTC/USD",
        direction=1,
        weight=2.0,
        raw_score=0.8,
        strategy_name="TrendFollower",
        timestamp=now,
    )
    s2 = SignalInput(
        signal_id="sig_2",
        symbol="BTC/USD",
        direction=1,
        weight=1.0,
        raw_score=0.6,
        strategy_name="MLAlpha",
        timestamp=now,
    )
    s3 = SignalInput(
        signal_id="sig_3",
        symbol="ETH/USD",
        direction=-1,
        weight=1.5,
        raw_score=-0.7,
        strategy_name="MeanReversion",
        timestamp=now,
    )
    return [s1, s2, s3]


def test_decision_engine_pipeline(sample_signals):
    engine = DecisionEngine()
    mkt_ctx = MarketContext(regime="TRENDING_BULL", is_liquid=True, spread_bps=2.5)
    risk_ctx = RiskContext(available_cash=50000.0, max_position_size=10000.0)

    decisions = engine.process_pipeline(sample_signals, mkt_ctx, risk_ctx)

    assert len(decisions) == 2  # BTC/USD and ETH/USD

    btc_dec = next(d for d in decisions if d.symbol == "BTC/USD")
    assert btc_dec.action == DecisionAction.BUY
    assert btc_dec.confidence > 0.5
    assert btc_dec.target_size > 0

    eth_dec = next(d for d in decisions if d.symbol == "ETH/USD")
    assert eth_dec.action == DecisionAction.SELL


def test_conflict_resolution_and_risk_override():
    engine = DecisionEngine()

    now = time.time()
    # Opposing equal signals for AAPL
    s_buy = SignalInput("s1", "AAPL", direction=1, weight=1.0, raw_score=0.5, timestamp=now)
    s_sell = SignalInput("s2", "AAPL", direction=-1, weight=1.0, raw_score=-0.5, timestamp=now)

    # 1. Neutral netting test
    decisions = engine.process_pipeline([s_buy, s_sell])
    aapl_dec = decisions[0]
    assert aapl_dec.action == DecisionAction.HOLD
    assert aapl_dec.target_size == 0.0

    # 2. Risk Kill Switch override test
    risk_killed = RiskContext(kill_switch_active=True)
    decisions_kill = engine.process_pipeline([s_buy], risk_context=risk_killed)
    assert decisions_kill[0].action == DecisionAction.CLOSE_ALL
    assert decisions_kill[0].urgency == ExecutionUrgency.KILL
