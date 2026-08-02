"""
AlphaQuant AI - CSV Data Cleaner

Production-grade data cleaning engine for raw ingested OHLCV DataFrames.
Normalizes timezones, standardizes column names, removes duplicates,
handles invalid prices, and fills missing periodic time series gaps.
"""

from __future__ import annotations

from typing import Optional
import logging
import pandas as pd

from alphaquant.shared.utils import TIMEZONE_UTC, to_utc

logger = logging.getLogger(__name__)


class CSVDataCleaner:
    """
    Cleaner for raw CSV financial OHLCV DataFrames.
    """

    def __init__(self, target_tz: str = TIMEZONE_UTC) -> None:
        self.target_tz = target_tz

    def standardize_columns(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Clean and normalize DataFrame column headers (lowercased, stripped, underscores).

        Args:
            df: Input DataFrame.

        Returns:
            DataFrame with standardized column names.
        """
        cleaned_df = df.copy()
        cleaned_df.columns = [str(c).strip().lower().replace(" ", "_") for c in cleaned_df.columns]

        # Common column alias mappings
        col_mappings = {
            "date": "timestamp",
            "time": "timestamp",
            "datetime": "timestamp",
            "timestamp_utc": "timestamp",
            "vol": "volume",
            "vol_base": "volume",
            "ticker": "symbol",
        }
        cleaned_df = cleaned_df.rename(columns=col_mappings)
        return cleaned_df

    def normalize_timezone(
        self,
        df: pd.DataFrame,
        timestamp_col: str = "timestamp",
        source_tz: str = "UTC",
    ) -> pd.DataFrame:
        """
        Convert timestamps from source timezone to target timezone (default: UTC).

        Args:
            df: Input DataFrame.
            timestamp_col: Timestamp column.
            source_tz: Source timezone string if datetimes are naive.

        Returns:
            DataFrame with timezone-aware UTC datetime timestamps.
        """
        cleaned_df = df.copy()
        if timestamp_col not in cleaned_df.columns:
            return cleaned_df

        # Parse to datetime
        ts_series = pd.to_datetime(cleaned_df[timestamp_col], errors="coerce")

        # Handle tz-naive vs tz-aware
        if ts_series.dt.tz is None:
            ts_series = ts_series.dt.tz_localize(source_tz, ambiguous="naive")

        # Convert to target timezone (UTC)
        ts_series = ts_series.dt.tz_convert(self.target_tz)
        cleaned_df[timestamp_col] = ts_series
        logger.info(f"Normalized {len(cleaned_df)} timestamps to timezone '{self.target_tz}'")
        return cleaned_df

    def deduplicate_candles(
        self,
        df: pd.DataFrame,
        timestamp_col: str = "timestamp",
        keep: str = "last",
    ) -> pd.DataFrame:
        """
        Remove duplicate timestamp records.

        Args:
            df: DataFrame to deduplicate.
            timestamp_col: Timestamp column.
            keep: Which duplicate to keep ('last', 'first').

        Returns:
            Deduplicated DataFrame sorted by timestamp.
        """
        if timestamp_col not in df.columns:
            return df

        initial_count = len(df)
        subset_cols = [timestamp_col]
        if "symbol" in df.columns:
            subset_cols.append("symbol")

        cleaned_df = df.drop_duplicates(subset=subset_cols, keep=keep)  # type: ignore[arg-type]
        cleaned_df = cleaned_df.sort_values(by=timestamp_col).reset_index(drop=True)

        removed = initial_count - len(cleaned_df)
        if removed > 0:
            logger.info(f"Removed {removed} duplicate rows from DataFrame")
        return cleaned_df

    def clean_invalid_prices(
        self, df: pd.DataFrame, drop_invalid: bool = True
    ) -> pd.DataFrame:
        """
        Filter or correct invalid price and volume records (non-positive prices, High < Low).

        Args:
            df: Input DataFrame.
            drop_invalid: If True, drop invalid rows; otherwise log warnings.

        Returns:
            Cleaned DataFrame.
        """
        cleaned_df = df.copy()
        initial_count = len(cleaned_df)

        price_cols = [c for c in ["open", "high", "low", "close"] if c in cleaned_df.columns]
        if price_cols:
            # Mask for positive prices
            positive_mask = (cleaned_df[price_cols] > 0).all(axis=1)
            cleaned_df = cleaned_df[positive_mask]

        if "high" in cleaned_df.columns and "low" in cleaned_df.columns:
            valid_hl = cleaned_df["high"] >= cleaned_df["low"]
            cleaned_df = cleaned_df[valid_hl]

        if "volume" in cleaned_df.columns:
            valid_vol = cleaned_df["volume"] >= 0
            cleaned_df = cleaned_df[valid_vol]

        dropped = initial_count - len(cleaned_df)
        if dropped > 0:
            logger.warning(f"Dropped {dropped} rows with invalid/corrupted price or volume values")

        return cleaned_df.reset_index(drop=True)

    def fill_missing_candles(
        self,
        df: pd.DataFrame,
        interval: str = "1d",
        timestamp_col: str = "timestamp",
        fill_method: str = "ffill",
    ) -> pd.DataFrame:
        """
        Fill missing periodic time series gaps by reindexing onto a complete frequency grid.

        Args:
            df: Input DataFrame.
            interval: Timeframe ('1m', '5m', '15m', '1h', '1d').
            timestamp_col: Timestamp column.
            fill_method: Imputation method ('ffill', 'drop').

        Returns:
            DataFrame with continuous periodic timestamps.
        """
        if df.empty or timestamp_col not in df.columns:
            return df

        freq_map = {
            "1m": "1min",
            "5m": "5min",
            "15m": "15min",
            "30m": "30min",
            "1h": "1h",
            "4h": "4h",
            "1d": "1d",
        }
        pd_freq = freq_map.get(interval, "1d")

        cleaned_df = df.copy()
        cleaned_df[timestamp_col] = pd.to_datetime(cleaned_df[timestamp_col])
        cleaned_df = cleaned_df.set_index(timestamp_col).sort_index()

        min_ts = cleaned_df.index.min()
        max_ts = cleaned_df.index.max()

        full_grid = pd.date_range(start=min_ts, end=max_ts, freq=pd_freq, tz=cleaned_df.index.tz, name=timestamp_col)
        reindexed_df = cleaned_df.reindex(full_grid)

        if fill_method == "ffill":
            # Forward-fill prices (close -> open/high/low/close)
            if "close" in reindexed_df.columns:
                reindexed_df["close"] = reindexed_df["close"].ffill()
                for c in ["open", "high", "low"]:
                    if c in reindexed_df.columns:
                        reindexed_df[c] = reindexed_df[c].fillna(reindexed_df["close"])

            if "volume" in reindexed_df.columns:
                reindexed_df["volume"] = reindexed_df["volume"].fillna(0.0)

            if "symbol" in reindexed_df.columns:
                reindexed_df["symbol"] = reindexed_df["symbol"].ffill()

        res = reindexed_df.reset_index()
        logger.info(f"Filled missing candles grid: expanded dataset to {len(res)} rows")
        return res

    def run_pipeline(
        self,
        df: pd.DataFrame,
        interval: str = "1d",
        source_tz: str = "UTC",
        fill_gaps: bool = False,
    ) -> pd.DataFrame:
        """
        Execute full cleaning pipeline: standardize, normalize timezone, clean prices, deduplicate, and fill gaps.

        Args:
            df: Raw DataFrame.
            interval: Timeframe string.
            source_tz: Source timezone.
            fill_gaps: Whether to fill missing time gaps.

        Returns:
            Cleaned and normalized DataFrame.
        """
        df_clean = self.standardize_columns(df)
        df_clean = self.normalize_timezone(df_clean, source_tz=source_tz)
        df_clean = self.clean_invalid_prices(df_clean, drop_invalid=True)
        df_clean = self.deduplicate_candles(df_clean)

        if fill_gaps:
            df_clean = self.fill_missing_candles(df_clean, interval=interval)

        return df_clean


__all__ = ["CSVDataCleaner"]
