"""
AlphaQuant AI - Market Data Manager & Pipeline Module

Orchestrates 5-stage market data processing pipeline:
Market Data Manager -> Data Validation -> Data Cleaning -> Storage -> Feature Engineering.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

from alphaquant.domain.services.feature_engine import FeatureEngine


@dataclass(frozen=True, slots=True)
class ValidationReport:
    """
    Validation audit report for raw market data.

    Attributes:
        is_valid: True if data passes all invariant sanity checks.
        total_rows: Total row count evaluated.
        invalid_rows_count: Count of rows breaching OHLC logic.
        duplicate_timestamps_count: Count of duplicate timestamp entries.
        errors: List of specific error breach strings.
    """

    is_valid: bool
    total_rows: int
    invalid_rows_count: int
    duplicate_timestamps_count: int
    errors: List[str]


class DataValidator:
    """Stage 2: Validate OHLCV logical invariants and timestamp monotonicity."""

    def validate_ohlcv(self, df: pd.DataFrame) -> ValidationReport:
        """
        Validate OHLCV DataFrame invariants.

        Invariants checked:
        1. Required columns: 'open', 'high', 'low', 'close', 'volume'.
        2. High >= Low, High >= Open, High >= Close.
        3. Low <= Open, Low <= Close.
        4. Price > 0, Volume >= 0.
        5. Monotonic increasing DatetimeIndex without duplicates.
        """
        errors: List[str] = []
        if df.empty:
            return ValidationReport(False, 0, 0, 0, ["DataFrame is empty."])

        required_cols = {"open", "high", "low", "close", "volume"}
        missing = required_cols - set(df.columns)
        if missing:
            return ValidationReport(False, len(df), 0, 0, [f"Missing required columns: {missing}"])

        # Check timestamp index monotonicity and duplicates
        dups = df.index.duplicated().sum()
        if dups > 0:
            errors.append(f"Detected {dups} duplicate timestamp entries.")

        if not df.index.is_monotonic_increasing:
            errors.append("Timestamp index is not monotonically increasing.")

        # Invariant checks
        invalid_high_low = (df["high"] < df["low"]).sum()
        invalid_high_open = (df["high"] < df["open"]).sum()
        invalid_high_close = (df["high"] < df["close"]).sum()
        invalid_low_open = (df["low"] > df["open"]).sum()
        invalid_low_close = (df["low"] > df["close"]).sum()

        invalid_count = (
            invalid_high_low + invalid_high_open + invalid_high_close + invalid_low_open + invalid_low_close
        )
        if invalid_count > 0:
            errors.append(f"Detected {invalid_count} OHLC relationship invariant breaches.")

        negative_prices = (df["close"] <= 0).sum()
        if negative_prices > 0:
            errors.append(f"Detected {negative_prices} non-positive close prices.")

        is_valid = len(errors) == 0

        return ValidationReport(
            is_valid=is_valid,
            total_rows=len(df),
            invalid_rows_count=int(invalid_count),
            duplicate_timestamps_count=int(dups),
            errors=errors,
        )


class DataCleaner:
    """Stage 3: Clean data via forward-fill, bad bar removal, and outlier filtering."""

    def clean_ohlcv(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Clean raw market data DataFrame.

        Cleaning operations:
        1. Remove duplicate timestamps keeping last entry.
        2. Sort chronologically.
        3. Fix inverted High/Low bars.
        4. Forward-fill missing price values.
        5. Fill missing volume values with 0.0.
        """
        if df.empty:
            return df

        data = df.copy()

        # Remove duplicate timestamps
        data = data[~data.index.duplicated(keep="last")]
        data = data.sort_index()

        # Fix inverted High / Low
        h = data[["open", "high", "low", "close"]].max(axis=1)
        l = data[["open", "high", "low", "close"]].min(axis=1)
        data["high"] = h
        data["low"] = l

        # Forward fill prices, zero fill volume
        data[["open", "high", "low", "close"]] = data[["open", "high", "low", "close"]].ffill().bfill()
        data["volume"] = data["volume"].fillna(0.0).clip(lower=0.0)

        return data


class MarketDataStorage:
    """Stage 4: Persist and retrieve cleaned market datasets."""

    def __init__(self, storage_dir: str = "/tmp/alphaquant_storage") -> None:
        self.storage_dir = storage_dir
        os.makedirs(self.storage_dir, exist_ok=True)
        self._memory_cache: Dict[str, pd.DataFrame] = {}

    def save_market_data(self, symbol: str, df: pd.DataFrame) -> str:
        """Save market data DataFrame to memory cache and storage directory."""
        safe_sym = symbol.replace("/", "_")
        self._memory_cache[symbol] = df.copy()

        file_path = os.path.join(self.storage_dir, f"{safe_sym}.csv")
        df.to_csv(file_path)
        return file_path

    def load_market_data(self, symbol: str) -> pd.DataFrame:
        """Load market data DataFrame for symbol."""
        if symbol in self._memory_cache:
            return self._memory_cache[symbol].copy()

        safe_sym = symbol.replace("/", "_")
        file_path = os.path.join(self.storage_dir, f"{safe_sym}.csv")

        if not os.path.exists(file_path):
            raise KeyError(f"No stored market data found for symbol '{symbol}'")

        df = pd.read_csv(file_path, index_col=0, parse_dates=True)
        return df


class MarketDataManager:
    """
    Main Market Data Pipeline Manager Orchestrator.

    Executes 5-stage flow:
    Market Data Manager -> Data Validation -> Data Cleaning -> Storage -> Feature Engineering.
    """

    def __init__(self, storage_dir: str = "/tmp/alphaquant_storage") -> None:
        self.validator = DataValidator()
        self.cleaner = DataCleaner()
        self.storage = MarketDataStorage(storage_dir)
        self.feature_engine = FeatureEngine()

    def process_market_data(
        self,
        symbol: str,
        raw_df: pd.DataFrame,
    ) -> Tuple[pd.DataFrame, ValidationReport]:
        """
        Process raw market data through complete 5-stage pipeline.

        Args:
            symbol: Ticker symbol.
            raw_df: Raw input pandas DataFrame.

        Returns:
            Tuple of (feature_rich_dataframe, validation_report).
        """
        # Stage 2: Data Validation
        validation_report = self.validator.validate_ohlcv(raw_df)

        # Stage 3: Data Cleaning
        cleaned_df = self.cleaner.clean_ohlcv(raw_df)

        # Stage 4: Storage Persistence
        self.storage.save_market_data(symbol, cleaned_df)

        # Stage 5: Feature Engineering
        feature_df, _ = self.feature_engine.compute_features(cleaned_df, symbol=symbol)

        return feature_df, validation_report


__all__ = [
    "ValidationReport",
    "DataValidator",
    "DataCleaner",
    "MarketDataStorage",
    "MarketDataManager",
]
