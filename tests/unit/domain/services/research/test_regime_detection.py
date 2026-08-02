"""
Unit tests for Market Regime Detection module.
"""

from decimal import Decimal
import pytest
import pandas as pd
import numpy as np

from alphaquant.domain.services.research.regime_detection import (
    GaussianHMM,
    MarketRegimeDetector,
    MarketRegimeType,
    RegimeDetectionResult,
)


@pytest.fixture
def sample_ohlcv_data():
    dates = pd.date_range("2023-01-01", periods=100, freq="D")
    rng = np.random.default_rng(seed=42)

    close_prices = 100.0 + np.cumsum(rng.normal(loc=0.5, scale=1.5, size=100))
    high_prices = close_prices + rng.uniform(0.5, 2.0, size=100)
    low_prices = close_prices - rng.uniform(0.5, 2.0, size=100)
    open_prices = low_prices + rng.uniform(0.1, 1.0, size=100)
    volume = rng.integers(1000, 5000, size=100)

    df = pd.DataFrame(
        {
            "open": open_prices,
            "high": high_prices,
            "low": low_prices,
            "close": close_prices,
            "volume": volume,
        },
        index=dates,
    )
    return df


def test_gaussian_hmm():
    rng = np.random.default_rng(seed=42)
    returns = rng.normal(loc=0.001, scale=0.01, size=100)

    hmm = GaussianHMM(n_components=3, n_iter=10)
    states, posteriors = hmm.fit_predict(returns)

    assert len(states) == 100
    assert posteriors.shape == (100, 3)
    assert np.allclose(np.sum(posteriors, axis=1), 1.0)


def test_market_regime_detector(sample_ohlcv_data):
    detector = MarketRegimeDetector()
    result = detector.detect_regimes(sample_ohlcv_data)

    assert isinstance(result, RegimeDetectionResult)
    assert isinstance(result.current_regime, MarketRegimeType)
    assert "regime" in result.regimes_df.columns
    assert "confidence" in result.regimes_df.columns
    assert "adx" in result.regimes_df.columns
    assert "atr" in result.regimes_df.columns
    assert len(result.summary_counts) > 0
