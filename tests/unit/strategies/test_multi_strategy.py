"""
Unit tests for Phase C Multi-Strategy Portfolio & Dynamic Regime Allocator:
- 8 Core Trading Strategies (Trend Following, Mean Reversion, Breakout, Momentum, Volatility, SMC, ML-Only, Ensemble)
- MultiStrategyPortfolioManager
"""

import numpy as np
import pandas as pd
import pytest

from alphaquant.strategies import (
    BreakoutStrategy,
    EnsembleStrategy,
    MLOnlyStrategy,
    MeanReversionStrategy,
    MomentumStrategy,
    MultiStrategyPortfolioManager,
    SmartMoneyConceptsStrategy,
    StrategySignal,
    StrategyType,
    TrendFollowingStrategy,
    VolatilityStrategy,
)


def make_sample_ohlcv(n: int = 100) -> pd.DataFrame:
    dates = pd.date_range("2026-01-01", periods=n, freq="1h")
    np.random.seed(42)
    close = 100.0 + np.cumsum(np.random.randn(n) * 0.5)
    high = close + np.random.rand(n) * 0.5
    low = close - np.random.rand(n) * 0.5
    open_p = close + np.random.randn(n) * 0.2
    volume = np.random.randint(1000, 5000, size=n)

    return pd.DataFrame({"open": open_p, "high": high, "low": low, "close": close, "volume": volume}, index=dates)


def test_trend_following_strategy():
    strat = TrendFollowingStrategy()
    df = make_sample_ohlcv(100)
    sig = strat.generate_signal("EUR/USD", df)

    assert isinstance(sig, StrategySignal)
    assert sig.strategy_type == StrategyType.TREND_FOLLOWING


def test_mean_reversion_strategy():
    strat = MeanReversionStrategy()
    df = make_sample_ohlcv(100)
    sig = strat.generate_signal("EUR/USD", df)

    assert isinstance(sig, StrategySignal)
    assert sig.strategy_type == StrategyType.MEAN_REVERSION


def test_breakout_strategy():
    strat = BreakoutStrategy()
    df = make_sample_ohlcv(100)
    sig = strat.generate_signal("EUR/USD", df)

    assert isinstance(sig, StrategySignal)
    assert sig.strategy_type == StrategyType.BREAKOUT


def test_momentum_strategy():
    strat = MomentumStrategy()
    df = make_sample_ohlcv(100)
    sig = strat.generate_signal("EUR/USD", df)

    assert isinstance(sig, StrategySignal)
    assert sig.strategy_type == StrategyType.MOMENTUM


def test_volatility_strategy():
    strat = VolatilityStrategy()
    df = make_sample_ohlcv(100)
    sig = strat.generate_signal("EUR/USD", df)

    assert isinstance(sig, StrategySignal)
    assert sig.strategy_type == StrategyType.VOLATILITY


def test_smc_strategy():
    strat = SmartMoneyConceptsStrategy()
    df = make_sample_ohlcv(100)
    sig = strat.generate_signal("EUR/USD", df)

    assert isinstance(sig, StrategySignal)
    assert sig.strategy_type == StrategyType.SMART_MONEY_CONCEPTS


def test_ml_only_strategy():
    strat = MLOnlyStrategy(model_prediction_prob=0.78, model_direction=1)
    df = make_sample_ohlcv(10)
    sig = strat.generate_signal("EUR/USD", df)

    assert sig.direction == 1
    assert sig.confidence == 0.78


def test_ensemble_strategy():
    ensemble = EnsembleStrategy()
    df = make_sample_ohlcv(100)
    sig = ensemble.generate_signal("EUR/USD", df)

    assert isinstance(sig, StrategySignal)
    assert sig.strategy_type == StrategyType.ENSEMBLE


def test_multi_strategy_portfolio_manager_regime_allocation():
    manager = MultiStrategyPortfolioManager()
    df = make_sample_ohlcv(100)

    # 1. Bull Trend Regime -> Activates Trend Following, Momentum, SMC, Ensemble
    bull_strats = manager.select_active_strategies("Bull Trend")
    assert len(bull_strats) == 4
    bull_names = [s.name for s in bull_strats]
    assert "Trend Following" in bull_names
    assert "Momentum" in bull_names

    # 2. High Volatility Choppy Regime -> Activates Mean Reversion, Volatility, Ensemble
    high_vol_strats = manager.select_active_strategies("High Volatility Choppy")
    assert len(high_vol_strats) == 3
    high_vol_names = [s.name for s in high_vol_strats]
    assert "Mean Reversion" in high_vol_names
    assert "Volatility" in high_vol_names

    # 3. Portfolio signals generation
    signals = manager.generate_portfolio_signals("EUR/USD", df, market_regime="Bull Trend")
    assert len(signals) == 4
