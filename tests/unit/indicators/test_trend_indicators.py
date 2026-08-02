"""
Unit tests for Trend Indicators (SMA, EMA, VWMA, ADX).
"""

import numpy as np
import pandas as pd
import pytest

from alphaquant.domain.indicators.trend import ADX, EMA, SMA, VWMA


@pytest.fixture
def sample_price_series() -> pd.Series:
    return pd.Series([10.0, 20.0, 30.0, 40.0, 50.0, 60.0, 70.0, 80.0, 90.0, 100.0])


@pytest.fixture
def sample_ohlcv_df() -> pd.DataFrame:
    dates = pd.date_range("2026-08-01", periods=30, freq="1D")
    np.random.seed(42)
    close = np.linspace(100, 130, 30) + np.random.normal(0, 1, 30)
    high = close + np.random.uniform(0.5, 2.0, 30)
    low = close - np.random.uniform(0.5, 2.0, 30)
    open_p = close + np.random.uniform(-0.5, 0.5, 30)
    volume = np.random.uniform(1000, 5000, 30)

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


class TestSMA:
    def test_sma_calculation(self, sample_price_series: pd.Series) -> None:
        indicator = SMA(period=3)
        res = indicator.calculate(sample_price_series)

        assert len(res) == len(sample_price_series)
        assert pd.isna(res.iloc[0]) and pd.isna(res.iloc[1])
        assert res.iloc[2] == pytest.approx(20.0)  # (10 + 20 + 30) / 3
        assert res.iloc[3] == pytest.approx(30.0)  # (20 + 30 + 40) / 3

    def test_sma_with_dataframe(self, sample_ohlcv_df: pd.DataFrame) -> None:
        indicator = SMA(period=5)
        res = indicator.calculate(sample_ohlcv_df, price_col="close")
        assert isinstance(res, pd.Series)
        assert len(res) == 30

    def test_sma_invalid_period(self) -> None:
        with pytest.raises(ValueError, match="positive integer"):
            SMA(period=0)


class TestEMA:
    def test_ema_calculation(self, sample_price_series: pd.Series) -> None:
        indicator = EMA(period=3)
        res = indicator.calculate(sample_price_series)

        assert len(res) == len(sample_price_series)
        # Weight alpha = 2 / (3 + 1) = 0.5
        assert not pd.isna(res.iloc[2])
        assert res.iloc[-1] > res.iloc[2]

    def test_ema_missing_column(self, sample_ohlcv_df: pd.DataFrame) -> None:
        indicator = EMA(period=5)
        with pytest.raises(KeyError):
            indicator.calculate(sample_ohlcv_df, price_col="non_existent")


class TestVWMA:
    def test_vwma_calculation(self, sample_ohlcv_df: pd.DataFrame) -> None:
        indicator = VWMA(period=5)
        res = indicator.calculate(sample_ohlcv_df, price_col="close", volume_col="volume")

        assert isinstance(res, pd.Series)
        assert len(res) == 30
        assert pd.isna(res.iloc[3])
        assert not pd.isna(res.iloc[4])

    def test_vwma_requires_dataframe(self, sample_price_series: pd.Series) -> None:
        indicator = VWMA(period=5)
        with pytest.raises(TypeError):
            indicator.calculate(sample_price_series)  # type: ignore[arg-type]


class TestADX:
    def test_adx_calculation(self, sample_ohlcv_df: pd.DataFrame) -> None:
        indicator = ADX(period=14)
        res_df = indicator.calculate(sample_ohlcv_df)

        assert isinstance(res_df, pd.DataFrame)
        assert "ADX_14" in res_df.columns
        assert "PLUS_DI_14" in res_df.columns
        assert "MINUS_DI_14" in res_df.columns
        assert len(res_df) == len(sample_ohlcv_df)

    def test_adx_missing_columns(self) -> None:
        df = pd.DataFrame({"close": [10, 12, 11]})
        indicator = ADX(period=14)
        with pytest.raises(KeyError):
            indicator.calculate(df)
