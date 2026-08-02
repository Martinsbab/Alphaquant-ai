"""
AlphaQuant AI - Strategy Research Laboratory Dataset Manager

Provides dataset versioning, multi-dataset management, feature view slicing,
train/validation/test dataset splits, and deterministic SHA256 hashing for reproducibility.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, List, Optional, Tuple
import numpy as np
import pandas as pd

from alphaquant.shared.kernel.types import Symbol, Timestamp, now_utc


@dataclass(frozen=True, slots=True)
class DatasetVersion:
    """
    Metadata version information for a research dataset snapshot.

    Attributes:
        name: Unique dataset version name identifier.
        symbols: List of symbols included in dataset.
        start_date: Dataset start timestamp.
        end_date: Dataset end timestamp.
        resolution: Data bar resolution (e.g. 1d, 1h, 5m).
        feature_columns: List of feature names present in DataFrame.
        row_count: Total row count.
        content_hash: SHA256 content checksum of dataset data.
        created_at: Version registration timestamp.
    """

    name: str
    symbols: List[Symbol]
    start_date: str
    end_date: str
    resolution: str
    feature_columns: List[str]
    row_count: int
    content_hash: str
    created_at: str = field(default_factory=lambda: now_utc().isoformat())


@dataclass(frozen=True, slots=True)
class DataSplit:
    """
    Train / Validation / Test data split configuration.

    Attributes:
        train_df: Training period DataFrame.
        val_df: Validation period DataFrame.
        test_df: Out-of-sample Test period DataFrame.
        split_ratios: Ratios (e.g. 0.7, 0.15, 0.15).
    """

    train_df: pd.DataFrame
    val_df: pd.DataFrame
    test_df: pd.DataFrame
    split_ratios: Tuple[float, float, float]


class DatasetManager:
    """
    Service managing multi-dataset registration, feature views, data splits,
    and deterministic hashing for quantitative strategy research.
    """

    def __init__(self) -> None:
        self._datasets: Dict[str, pd.DataFrame] = {}
        self._versions: Dict[str, DatasetVersion] = {}

    def register_dataset(
        self,
        name: str,
        df: pd.DataFrame,
        symbols: List[Symbol],
        resolution: str = "1d",
    ) -> DatasetVersion:
        """
        Register a market dataset, compute its content SHA256 hash, and store version metadata.

        Args:
            name: Dataset identifier name.
            df: pandas DataFrame containing market features and OHLCV data.
            symbols: List of constituent Symbols.
            resolution: Bar resolution string.

        Returns:
            DatasetVersion descriptor.
        """
        if df.empty:
            raise ValueError(f"Cannot register empty dataset for '{name}'")

        # Compute deterministic SHA256 content hash over DataFrame values
        data_bytes = pd.util.hash_pandas_object(df, index=True).values.tobytes()
        content_hash = hashlib.sha256(data_bytes).hexdigest()

        start_str = str(df.index[0]) if len(df.index) > 0 else ""
        end_str = str(df.index[-1]) if len(df.index) > 0 else ""

        version = DatasetVersion(
            name=name,
            symbols=symbols,
            start_date=start_str,
            end_date=end_str,
            resolution=resolution,
            feature_columns=list(df.columns),
            row_count=len(df),
            content_hash=content_hash,
        )

        self._datasets[name] = df.copy()
        self._versions[name] = version
        return version

    def get_dataset(self, name: str) -> pd.DataFrame:
        """
        Fetch registered dataset DataFrame.

        Args:
            name: Dataset name.

        Returns:
            pandas DataFrame.
        """
        if name not in self._datasets:
            raise KeyError(f"Dataset '{name}' is not registered in DatasetManager.")
        return self._datasets[name].copy()

    def get_version(self, name: str) -> DatasetVersion:
        """
        Fetch registered DatasetVersion metadata.

        Args:
            name: Dataset name.

        Returns:
            DatasetVersion metadata object.
        """
        if name not in self._versions:
            raise KeyError(f"Dataset '{name}' is not registered in DatasetManager.")
        return self._versions[name]

    def create_splits(
        self,
        name: str,
        train_ratio: float = 0.7,
        val_ratio: float = 0.15,
        test_ratio: float = 0.15,
    ) -> DataSplit:
        """
        Create chronological train, validation, and test splits for a dataset.

        Args:
            name: Dataset name.
            train_ratio: Ratio of data for training (e.g. 0.7).
            val_ratio: Ratio of data for validation (e.g. 0.15).
            test_ratio: Ratio of data for testing (e.g. 0.15).

        Returns:
            DataSplit container.
        """
        if not abs((train_ratio + val_ratio + test_ratio) - 1.0) < 1e-5:
            raise ValueError("Split ratios must sum to 1.0")

        df = self.get_dataset(name)
        n = len(df)

        train_end = int(n * train_ratio)
        val_end = train_end + int(n * val_ratio)

        train_df = df.iloc[:train_end]
        val_df = df.iloc[train_end:val_end]
        test_df = df.iloc[val_end:]

        return DataSplit(
            train_df=train_df,
            val_df=val_df,
            test_df=test_df,
            split_ratios=(train_ratio, val_ratio, test_ratio),
        )

    def list_datasets(self) -> List[DatasetVersion]:
        """List all registered dataset versions."""
        return list(self._versions.values())


__all__ = [
    "DatasetVersion",
    "DataSplit",
    "DatasetManager",
]
