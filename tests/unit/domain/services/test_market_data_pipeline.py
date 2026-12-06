"""
Unit tests for Market Data Manager & 5-stage Pipeline module.
"""

from decimal import Decimal
import pytest
import pandas as pd
import numpy as np

from alphaquant.domain.services.market_data import (
    DataCleaner,
    DataValidator,
    MarketDataManager,
    MarketDataStorage,
    ValidationReport,
)


@pytest.fixture
def raw_market_data():
    dates = pd.date_range("2023-01-01", periods=50, freq="D")
    rng = np.random.default_rng(seed=42)

    close_prices = 100.0 + np.cumsum(rng.normal(0.5, 1.0, 50))
    high_prices = close_prices + rng.uniform(0.5, 2.0, 50)
    low_prices = close_prices - rng.uniform(0.5, 2.0, 50)
    open_prices = low_prices + rng.uniform(0.1, 1.0, 50)
    volume = rng.integers(1000, 5000, 50)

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


def test_market_data_pipeline_full_flow(raw_market_data, tmp_path):
    storage_dir = str(tmp_path / "market_data")
    manager = MarketDataManager(storage_dir=storage_dir)

    feature_df, report = manager.process_market_data("BTC/USD", raw_market_data)

    assert isinstance(report, ValidationReport)
    assert report.is_valid is True
    assert report.total_rows == 50

    # Verify storage stage
    loaded_df = manager.storage.load_market_data("BTC/USD")
    assert len(loaded_df) == 50

    # Verify feature engineering stage
    assert "RSI_14" in feature_df.columns
    assert "MACD_12_26_9" in feature_df.columns
    assert "BB_UPPER_20_2.0" in feature_df.columns


def test_data_cleaning_and_validation():
    dates = pd.date_range("2023-01-01", periods=10, freq="D")

    # Corrupted dataframe (inverted high/low, missing values)
    df = pd.DataFrame(
        {
            "open": [100.0] * 10,
            "high": [90.0] * 10,  # Inverted!
            "low": [110.0] * 10, # Inverted!
            "close": [105.0] * 10,
            "volume": [1000] * 10,
        },
        index=dates,
    )

    validator = DataValidator()
    report = validator.validate_ohlcv(df)
    assert report.is_valid is False
    assert report.invalid_rows_count > 0

    cleaner = DataCleaner()
    cleaned_df = cleaner.clean_ohlcv(df)

    # Inverted High/Low should be fixed
    assert (cleaned_df["high"] >= cleaned_df["low"]).all()

    report_clean = validator.validate_ohlcv(cleaned_df)
    assert report_clean.is_valid is True
