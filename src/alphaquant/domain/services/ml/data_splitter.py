"""
AlphaQuant AI - Machine Learning Time Series Data Splitter

Splits financial datasets chronologically with purged gap buffers between train, validation, and test splits.
"""

from __future__ import annotations

from typing import Tuple
import logging
import pandas as pd

logger = logging.getLogger(__name__)


class TimeSeriesDataSplitter:
    """
    Time series splitter enforcing strict temporal sequencing and purge gap buffers.
    """

    def split_temporal(
        self,
        df: pd.DataFrame,
        train_pct: float = 0.70,
        val_pct: float = 0.15,
        test_pct: float = 0.15,
        purge_bars: int = 10,
    ) -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
        """
        Split DataFrame into Train, Validation, and Test sets chronologically with purge gaps.

        Args:
            df: Input DataFrame sorted chronologically.
            train_pct: Train split ratio decimal (default: 0.70).
            val_pct: Validation split ratio decimal (default: 0.15).
            test_pct: Test split ratio decimal (default: 0.15).
            purge_bars: Number of buffer bars purged between splits to prevent overlap leakage.

        Returns:
            Tuple of (train_df, val_df, test_df).
        """
        if not abs((train_pct + val_pct + test_pct) - 1.0) < 1e-5:
            raise ValueError("Split ratios train_pct + val_pct + test_pct must sum to 1.0")

        n = len(df)
        if n < (purge_bars * 4):
            raise ValueError(f"Dataset size ({n}) too small for requested purge_bars ({purge_bars})")

        train_end_idx = int(n * train_pct)
        val_end_idx = int(n * (train_pct + val_pct))

        train_df = df.iloc[:train_end_idx]
        val_start_idx = min(train_end_idx + purge_bars, val_end_idx)
        val_df = df.iloc[val_start_idx:val_end_idx]

        test_start_idx = min(val_end_idx + purge_bars, n)
        test_df = df.iloc[test_start_idx:]

        logger.info(
            f"Split dataset (n={n}): Train={len(train_df)}, Val={len(val_df)}, Test={len(test_df)} (purged {purge_bars} bars between splits)"
        )
        return train_df, val_df, test_df


__all__ = ["TimeSeriesDataSplitter"]
