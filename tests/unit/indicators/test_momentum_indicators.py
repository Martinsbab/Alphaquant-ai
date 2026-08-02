"""
Unit tests for Momentum Indicators (RSI, MACD, Momentum, ROC, Stochastic, CCI, WilliamsR).
"""

import numpy as np
import pandas as pd
import pytest

from alphaquant.domain.indicators.momentum import (
    CCI,
    MACD,
    ROC,
    RSI,
    Momentum,
    Stochastic,
    WilliamsR,
)


@pytest.fixture
def sample_price_series() -> pd.Series:
    np.random.seed(42)
    prices = 100.0 + np.cumsum(np.random.normal(0, 1, 50))
    return pd.Series(prices)


@pytest.fixture
def sample_ohlcv_df() -> pd.DataFrame:
    dates = pd.date_range("2026-08-01", periods=50, freq="1D")
    np.random.seed(42)
    close = 100.0 + np.cumsum(np.random.normal(0, 1, 50))
    high = close + np.random.uniform(0.5, 2.0, 50)
    low = close - np.random.uniform(0.5, 2.0, 50)
    open_p = close + np.random.uniform(-0.5, 0.5, 50)
    volume = np.random.uniform(1000, 5000, 50)

    return pd.DataFrame(
        {
            "open": open_p,
            "high": high,
            "low": low,
            "close": close,
            "volume": volume,
        },
        index=dates,
    )


class TestMomentumIndicators:
    def test_rsi_calculation(self, sample_price_series: pd.Series) -> None:
        indicator = RSI(period=14)
        rsi = indicator.calculate(sample_price_series)

        assert isinstance(rsi, pd.Series)
        assert len(rsi) == len(sample_price_series)
        valid_rsi = rsi.dropna()
        assert (valid_rsi >= 0.0).all() and (valid_rsi <= 100.0).all()

    def test_macd_calculation(self, sample_price_series: pd.Series) -> None:
        indicator = MACD(fast_period=12, slow_period=26, signal_period=9)
        macd_df = indicator.calculate(sample_price_series)

        assert isinstance(macd_df, pd.DataFrame)
        assert "MACD_12_26_9" in macd_df.columns
        assert "SIGNAL_12_26_9" in macd_df.columns
        assert "HIST_12_26_9" in macd_df.columns
        assert len(macd_df) == len(sample_price_series)

    def test_macd_invalid_periods(self) -> None:
        with pytest.raises(ValueError, match="strictly less than"):
            MACD(fast_period=26, slow_period=12)

    def test_momentum_calculation(self, sample_price_series: pd.Series) -> None:
        indicator = Momentum(period=10)
        mom = indicator.calculate(sample_price_series)

        assert isinstance(mom, pd.Series)
        assert len(mom) == len(sample_price_series)
        assert mom.iloc[10] == pytest.approx(sample_price_series.iloc[10] - sample_price_series.iloc[0])

    def test_roc_calculation(self, sample_price_series: pd.Series) -> None:
        indicator = ROC(period=10)
        roc = indicator.calculate(sample_price_series)

        assert isinstance(roc, pd.Series)
        assert len(roc) == len(sample_price_series)
        expected = ((sample_price_series.iloc[10] - sample_price_series.iloc[0]) / sample_price_series.iloc[0]) * 100.0
        assert roc.iloc[10] == pytest.approx(expected)

    def test_stochastic_calculation(self, sample_ohlcv_df: pd.DataFrame) -> None:
        indicator = Stochastic(k_period=14, d_period=3, k_smooth=3)
        stoch_df = indicator.calculate(sample_ohlcv_df)

        assert isinstance(stoch_df, pd.DataFrame)
        assert "STOCH_K_14_3_3" in stoch_df.columns
        assert "STOCH_D_14_3_3" in stoch_df.columns
        valid_k = stoch_df["STOCH_K_14_3_3"].dropna()
        assert (valid_k >= 0.0).all() and (valid_k <= 100.0).all()

    def test_cci_calculation(self, sample_ohlcv_df: pd.DataFrame) -> None:
        indicator = CCI(period=20)
        cci = indicator.calculate(sample_ohlcv_df)

        assert isinstance(cci, pd.Series)
        assert len(cci) == len(sample_ohlcv_df)
        assert not pd.isna(cci.iloc[-1])

    def test_williams_r_calculation(self, sample_ohlcv_df: pd.DataFrame) -> None:
        indicator = WilliamsR(period=14)
        willr = indicator.calculate(sample_ohlcv_df)

        assert isinstance(willr, pd.Series)
        assert len(willr) == len(sample_ohlcv_df)
        valid_willr = willr.dropna()
        assert (valid_willr >= -100.0).all() and (valid_willr <= 0.0).all()
