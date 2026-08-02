"""
Unit tests for CSV data ingestion package (loader, validator, cleaner).
"""

import io
from datetime import datetime, timezone
from decimal import Decimal
import pandas as pd
import pytest

from alphaquant.infrastructure.data.csv import (
    CSVDataCleaner,
    CSVDataValidator,
    CSVLoader,
    CSVLoaderConfig,
    IngestionValidationReport,
)


@pytest.fixture
def sample_csv_data() -> str:
    return """timestamp,open,high,low,close,volume
2026-08-01 09:30:00,100.0,105.0,99.5,104.0,1000
2026-08-01 09:31:00,104.0,106.0,103.5,105.5,1500
2026-08-01 09:31:00,104.0,106.0,103.5,105.5,1500
2026-08-01 09:35:00,105.5,107.0,104.0,106.0,1200
"""


@pytest.fixture
def corrupted_csv_data() -> str:
    return """timestamp,open,high,low,close,volume
2026-08-01 09:30:00,-10.0,105.0,99.5,104.0,1000
2026-08-01 09:31:00,104.0,100.0,105.0,105.5,1500
"""


class TestCSVValidationAndCleaning:
    def test_validator_detects_duplicates_and_gaps(self, sample_csv_data: str) -> None:
        loader = CSVLoader()
        df = loader.load_raw_csv(io.StringIO(sample_csv_data))
        df = loader.cleaner.standardize_columns(df)

        validator = CSVDataValidator()
        report = validator.run_full_validation(df, interval="1m")

        assert report.total_rows == 4
        assert report.duplicate_count == 2
        assert report.missing_candles_count == 3  # Gap from 09:31 to 09:35
        assert len(report.gaps) == 1

    def test_cleaner_pipeline_normalizes_and_deduplicates(self, sample_csv_data: str) -> None:
        loader = CSVLoader()
        df = loader.load_raw_csv(io.StringIO(sample_csv_data))

        cleaner = CSVDataCleaner(target_tz="UTC")
        df_cleaned = cleaner.run_pipeline(df, interval="1m", source_tz="America/New_York", fill_gaps=True)

        assert len(df_cleaned) > 0
        assert "timestamp" in df_cleaned.columns
        assert df_cleaned["timestamp"].dt.tz is not None

    def test_loader_instantiates_market_candles(self, sample_csv_data: str) -> None:
        loader = CSVLoader()
        config = CSVLoaderConfig(symbol="AAPL", interval="1m", source_tz="America/New_York", auto_clean=True)
        candles = loader.load_candles(io.StringIO(sample_csv_data), config=config)

        assert len(candles) == 3  # Deduplicated from 4 to 3
        c0 = candles[0]
        assert c0.symbol == "AAPL"
        assert c0.open == Decimal("100.0")
        assert c0.high == Decimal("105.0")
        assert c0.volume == Decimal("1000")

    def test_cleaner_drops_corrupted_prices(self, corrupted_csv_data: str) -> None:
        loader = CSVLoader()
        df = loader.load_raw_csv(io.StringIO(corrupted_csv_data))
        df_clean = loader.cleaner.run_pipeline(df)

        assert len(df_clean) == 0  # Both invalid rows dropped
