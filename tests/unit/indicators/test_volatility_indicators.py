"""
Unit tests for Volatility Indicators (ATR, BollingerBands, KeltnerChannels, DonchianChannels, HistoricalVolatility).
"""

import numpy as np
import pandas as pd
import pytest

from alphaquant.domain.indicators.volatility import (
    ATR,
    BollingerBands,
    DonchianChannels,
    HistoricalVolatility,
    KeltnerChannels,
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


class TestVolatilityIndicators:
    def test_atr_calculation(self, sample_ohlcv_df: pd.DataFrame) -> None:
        indicator = ATR(period=14)
        atr_series = indicator.calculate(sample_ohlcv_df)

        assert isinstance(atr_series, pd.Series)
        assert len(atr_series) == len(sample_ohlcv_df)
        valid_atr = atr_series.dropna()
        assert (valid_atr > 0).all()

    def test_bollinger_bands_calculation(self, sample_price_series: pd.Series) -> None:
        indicator = BollingerBands(period=20, num_std=2.0)
        bb_df = indicator.calculate(sample_price_series)

        assert isinstance(bb_df, pd.DataFrame)
        assert "BB_UPPER_20_2.0" in bb_df.columns
        assert "BB_MIDDLE_20_2.0" in bb_df.columns
        assert "BB_LOWER_20_2.0" in bb_df.columns
        assert "BB_BANDWIDTH_20_2.0" in bb_df.columns

        valid = bb_df.dropna()
        assert (valid["BB_UPPER_20_2.0"] >= valid["BB_MIDDLE_20_2.0"]).all()
        assert (valid["BB_MIDDLE_20_2.0"] >= valid["BB_LOWER_20_2.0"]).all()

    def test_keltner_channels_calculation(self, sample_ohlcv_df: pd.DataFrame) -> None:
        indicator = KeltnerChannels(period=20, atr_multiplier=2.0)
        kc_df = indicator.calculate(sample_ohlcv_df)

        assert isinstance(kc_df, pd.DataFrame)
        assert "KELTNER_UPPER_20_2.0" in kc_df.columns
        assert "KELTNER_MIDDLE_20_2.0" in kc_df.columns
        assert "KELTNER_LOWER_20_2.0" in kc_df.columns

        valid = kc_df.dropna()
        assert (valid["KELTNER_UPPER_20_2.0"] >= valid["KELTNER_MIDDLE_20_2.0"]).all()
        assert (valid["KELTNER_MIDDLE_20_2.0"] >= valid["KELTNER_LOWER_20_2.0"]).all()

    def test_donchian_channels_calculation(self, sample_ohlcv_df: pd.DataFrame) -> None:
        indicator = DonchianChannels(period=20)
        dc_df = indicator.calculate(sample_ohlcv_df)

        assert isinstance(dc_df, pd.DataFrame)
        assert "DONCHIAN_UPPER_20" in dc_df.columns
        assert "DONCHIAN_MIDDLE_20" in dc_df.columns
        assert "DONCHIAN_LOWER_20" in dc_df.columns

        valid = dc_df.dropna()
        assert (valid["DONCHIAN_UPPER_20"] >= valid["DONCHIAN_MIDDLE_20"]).all()
        assert (valid["DONCHIAN_MIDDLE_20"] >= valid["DONCHIAN_LOWER_20"]).all()

    def test_historical_volatility_calculation(self, sample_price_series: pd.Series) -> None:
        indicator = HistoricalVolatility(period=20, annual_periods=252)
        hv_series = indicator.calculate(sample_price_series)

        assert isinstance(hv_series, pd.Series)
        assert len(hv_series) == len(sample_price_series)
        valid_hv = hv_series.dropna()
        assert (valid_hv > 0.0).all()
