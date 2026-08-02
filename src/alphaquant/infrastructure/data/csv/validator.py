"""
AlphaQuant AI - CSV Data Validator

Production-grade validation engine for financial OHLCV time series data.
Checks schemas, timestamp parsing/monotonicity, duplicate records, missing candle gaps,
and OHLC logical price integrity.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import List, Optional, Tuple
import logging
import pandas as pd

from alphaquant.shared.utils import parse_datetime, to_utc

logger = logging.getLogger(__name__)

# Standard expected column mappings
REQUIRED_OHLCV_COLUMNS = {"timestamp", "open", "high", "low", "close", "volume"}


@dataclass
class IngestionValidationReport:
    """
    Summary report containing results of CSV data validation.
    """

    total_rows: int = 0
    valid_rows: int = 0
    duplicate_count: int = 0
    missing_candles_count: int = 0
    invalid_timestamps_count: int = 0
    invalid_prices_count: int = 0
    gaps: List[Tuple[datetime, datetime]] = field(default_factory=list)
    errors: List[str] = field(default_factory=list)

    @property
    def is_valid(self) -> bool:
        """Returns True if dataset has no critical errors or invalid prices."""
        return len(self.errors) == 0 and self.invalid_prices_count == 0 and self.invalid_timestamps_count == 0


class CSVDataValidator:
    """
    Validator for OHLCV DataFrame time series datasets.
    """

    def __init__(self, required_columns: Optional[set[str]] = None) -> None:
        self.required_columns = required_columns or REQUIRED_OHLCV_COLUMNS

    def validate_schema(self, df: pd.DataFrame) -> List[str]:
        """
        Validate that all required OHLCV columns exist in the DataFrame.

        Args:
            df: Input DataFrame.

        Returns:
            List of error messages if columns are missing.
        """
        missing = self.required_columns - set(df.columns)
        if missing:
            err = f"Missing required columns in CSV: {sorted(list(missing))}"
            logger.error(err)
            return [err]
        return []

    def validate_timestamps(self, df: pd.DataFrame, timestamp_col: str = "timestamp") -> Tuple[int, List[str]]:
        """
        Validate timestamp column for nulls and monotonic ascending order.

        Args:
            df: DataFrame to validate.
            timestamp_col: Name of timestamp column.

        Returns:
            Tuple of (invalid_timestamp_count, error_messages).
        """
        errors: List[str] = []
        if timestamp_col not in df.columns:
            return 0, [f"Timestamp column '{timestamp_col}' not found"]

        null_count = df[timestamp_col].isnull().sum()
        if null_count > 0:
            err = f"Found {null_count} null/NaT timestamp entries"
            logger.warning(err)
            errors.append(err)

        ts_series = df[timestamp_col].dropna()
        if not ts_series.is_monotonic_increasing:
            err = "Timestamps are not strictly in monotonic ascending order"
            logger.warning(err)
            errors.append(err)

        return int(null_count), errors

    def validate_duplicates(self, df: pd.DataFrame, timestamp_col: str = "timestamp") -> int:
        """
        Identify duplicate timestamps in the dataset.

        Args:
            df: DataFrame to check.
            timestamp_col: Timestamp column name.

        Returns:
            Number of duplicate timestamp rows.
        """
        if timestamp_col not in df.columns:
            return 0

        duplicate_mask = df.duplicated(subset=[timestamp_col], keep=False)
        duplicate_count = int(duplicate_mask.sum())
        if duplicate_count > 0:
            logger.warning(f"Detected {duplicate_count} duplicate timestamp records")
        return duplicate_count

    def validate_missing_candles(
        self, df: pd.DataFrame, interval: str = "1d", timestamp_col: str = "timestamp"
    ) -> Tuple[int, List[Tuple[datetime, datetime]]]:
        """
        Detect gaps in periodic time series data based on expected candle interval.

        Args:
            df: DataFrame with datetime index or timestamp column.
            interval: Timeframe string ('1m', '5m', '15m', '1h', '1d').
            timestamp_col: Timestamp column name.

        Returns:
            Tuple of (missing_candles_count, list_of_gap_tuples).
        """
        if df.empty or timestamp_col not in df.columns:
            return 0, []

        freq_map = {
            "1m": timedelta(minutes=1),
            "5m": timedelta(minutes=5),
            "15m": timedelta(minutes=15),
            "30m": timedelta(minutes=30),
            "1h": timedelta(hours=1),
            "4h": timedelta(hours=4),
            "1d": timedelta(days=1),
        }
        delta = freq_map.get(interval, timedelta(days=1))

        ts_series = pd.to_datetime(df[timestamp_col]).dropna().sort_values()
        if len(ts_series) < 2:
            return 0, []

        diffs = ts_series.diff()
        gaps: List[Tuple[datetime, datetime]] = []
        missing_count = 0

        # Detect gaps where time difference exceeds 1.5 * expected delta
        threshold = delta * 1.5
        gap_indices = diffs[diffs > threshold].index

        for idx in gap_indices:
            prev_ts = ts_series.loc[idx - 1] if (idx - 1) in ts_series.index else ts_series.iloc[ts_series.index.get_loc(idx) - 1]
            curr_ts = ts_series.loc[idx]
            num_missing = int((curr_ts - prev_ts) / delta) - 1
            if num_missing > 0:
                missing_count += num_missing
                gaps.append((prev_ts.to_pydatetime(), curr_ts.to_pydatetime()))

        if missing_count > 0:
            logger.warning(f"Detected {missing_count} missing candles across {len(gaps)} gap periods for interval '{interval}'")

        return missing_count, gaps

    def validate_ohlc_integrity(self, df: pd.DataFrame) -> Tuple[int, List[str]]:
        """
        Validate logical OHLC price and volume relationships:
        - open, high, low, close > 0
        - high >= low
        - high >= open and high >= close
        - low <= open and low <= close
        - volume >= 0

        Args:
            df: DataFrame to validate.

        Returns:
            Tuple of (invalid_rows_count, list_of_error_strings).
        """
        errors: List[str] = []
        invalid_rows = 0

        for col in ["open", "high", "low", "close"]:
            if col in df.columns:
                non_positive = (df[col] <= 0).sum()
                if non_positive > 0:
                    err = f"Column '{col}' has {non_positive} non-positive values"
                    errors.append(err)
                    invalid_rows += non_positive

        if "high" in df.columns and "low" in df.columns:
            invalid_hl = (df["high"] < df["low"]).sum()
            if invalid_hl > 0:
                err = f"Found {invalid_hl} rows where High < Low"
                errors.append(err)
                invalid_rows += invalid_hl

        if "high" in df.columns and "open" in df.columns:
            invalid_ho = (df["high"] < df["open"]).sum()
            if invalid_ho > 0:
                err = f"Found {invalid_ho} rows where High < Open"
                errors.append(err)
                invalid_rows += invalid_ho

        if "low" in df.columns and "close" in df.columns:
            invalid_lc = (df["low"] > df["close"]).sum()
            if invalid_lc > 0:
                err = f"Found {invalid_lc} rows where Low > Close"
                errors.append(err)
                invalid_rows += invalid_lc

        if "volume" in df.columns:
            neg_vol = (df["volume"] < 0).sum()
            if neg_vol > 0:
                err = f"Column 'volume' has {neg_vol} negative values"
                errors.append(err)
                invalid_rows += neg_vol

        return invalid_rows, errors

    def run_full_validation(
        self, df: pd.DataFrame, interval: str = "1d", timestamp_col: str = "timestamp"
    ) -> IngestionValidationReport:
        """
        Run complete suite of validations against a CSV DataFrame.

        Args:
            df: DataFrame to validate.
            interval: Timeframe string.
            timestamp_col: Timestamp column.

        Returns:
            IngestionValidationReport object.
        """
        report = IngestionValidationReport(total_rows=len(df))

        # 1. Schema
        schema_errors = self.validate_schema(df)
        report.errors.extend(schema_errors)
        if schema_errors:
            return report

        # 2. Timestamps
        invalid_ts, ts_errors = self.validate_timestamps(df, timestamp_col)
        report.invalid_timestamps_count = invalid_ts
        report.errors.extend(ts_errors)

        # 3. Duplicates
        report.duplicate_count = self.validate_duplicates(df, timestamp_col)

        # 4. Missing Candles / Gaps
        missing_cnt, gaps = self.validate_missing_candles(df, interval, timestamp_col)
        report.missing_candles_count = missing_cnt
        report.gaps = gaps

        # 5. OHLC Price Integrity
        invalid_prices, price_errors = self.validate_ohlc_integrity(df)
        report.invalid_prices_count = invalid_prices
        report.errors.extend(price_errors)

        report.valid_rows = max(0, report.total_rows - report.invalid_timestamps_count - report.invalid_prices_count)
        logger.info(f"Validation complete: {report.valid_rows}/{report.total_rows} valid rows")
        return report


__all__ = [
    "IngestionValidationReport",
    "CSVDataValidator",
    "REQUIRED_OHLCV_COLUMNS",
]
