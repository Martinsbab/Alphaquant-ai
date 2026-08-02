"""
AlphaQuant AI - Feature Engine Service

Production-grade feature engineering service orchestrating market candle loading,
technical indicator calculations (Trend, Momentum, Volatility), market structure detection,
dataframe merging, duplicate column resolution, incremental updates, and SQLite storage.
Includes full dependency injection support.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import List, Optional, Sequence, Tuple, Union
import logging
import numpy as np
import pandas as pd

from alphaquant.domain.indicators.momentum import (
    CCI,
    MACD,
    ROC,
    RSI,
    Momentum,
    Stochastic,
    WilliamsR,
)
from alphaquant.domain.indicators.trend import ADX, EMA, SMA, VWMA, BaseIndicator
from alphaquant.domain.indicators.volatility import (
    ATR,
    BollingerBands,
    DonchianChannels,
    HistoricalVolatility,
    KeltnerChannels,
)
from alphaquant.domain.services.market_structure_service import MarketStructureService
from alphaquant.infrastructure.persistence.database import DatabaseManager, get_database_manager
from alphaquant.infrastructure.persistence.database.market_data_models import FeatureDataset, MarketCandle
from alphaquant.shared.utils import parse_datetime, to_utc

logger = logging.getLogger(__name__)


def get_default_indicator_pipeline() -> List[BaseIndicator]:
    """Factory creating default set of quantitative technical indicators."""
    return [
        SMA(period=20),
        EMA(period=20),
        VWMA(period=20),
        ADX(period=14),
        RSI(period=14),
        MACD(fast_period=12, slow_period=26, signal_period=9),
        Momentum(period=14),
        ROC(period=14),
        Stochastic(k_period=14, d_period=3, k_smooth=3),
        CCI(period=20),
        WilliamsR(period=14),
        ATR(period=14),
        BollingerBands(period=20, num_std=2.0),
        KeltnerChannels(period=20, atr_multiplier=2.0),
        DonchianChannels(period=20),
        HistoricalVolatility(period=20, annual_periods=252),
    ]


class FeatureEngine:
    """
    Feature Engine service for automated feature extraction, merging, deduplication,
    incremental updates, and SQLite persistence.
    """

    def __init__(
        self,
        db_manager: Optional[DatabaseManager] = None,
        indicators: Optional[Sequence[BaseIndicator]] = None,
        structure_service: Optional[MarketStructureService] = None,
    ) -> None:
        """
        Initialize FeatureEngine with Dependency Injection.

        Args:
            db_manager: Injected DatabaseManager instance (default: singleton).
            indicators: Injected sequence of BaseIndicator instances.
            structure_service: Injected MarketStructureService instance.
        """
        self.db_manager = db_manager or get_database_manager()
        self.indicators = list(indicators) if indicators is not None else get_default_indicator_pipeline()
        self.structure_service = structure_service or MarketStructureService()

    def deduplicate_columns(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Deduplicate DataFrame column names by suffixing duplicate keys (_1, _2).

        Args:
            df: Input DataFrame with potentially duplicated column names.

        Returns:
            DataFrame with guaranteed unique column names.
        """
        cols = list(df.columns)
        seen: dict[str, int] = {}
        new_cols: list[str] = []

        for col in cols:
            if col not in seen:
                seen[col] = 1
                new_cols.append(col)
            else:
                count = seen[col]
                seen[col] += 1
                new_cols.append(f"{col}_{count}")

        dedup_df = df.copy()
        dedup_df.columns = new_cols
        return dedup_df

    def compute_features(
        self,
        df: pd.DataFrame,
        symbol: str,
        timeframe: str = "1d",
        name: str = "default_features",
        version: str = "1.0.0",
    ) -> Tuple[pd.DataFrame, FeatureDataset]:
        """
        Execute full feature engineering pipeline over an OHLCV DataFrame.

        Steps:
        1. Validate raw OHLCV columns.
        2. Calculate all technical indicators (Trend, Momentum, Volatility).
        3. Detect market structure features (Swings, FVG, Order Blocks).
        4. Merge all components while avoiding duplicate columns.
        5. Construct ORM FeatureDataset model.

        Args:
            df: Input OHLCV DataFrame with timestamp index or column.
            symbol: Ticker symbol.
            timeframe: Timeframe interval string.
            name: Feature dataset name.
            version: Dataset version string.

        Returns:
            Tuple of (merged_feature_matrix_DataFrame, FeatureDataset_ORM_model).
        """
        logger.info(f"Computing features for symbol '{symbol}', timeframe '{timeframe}', dataset '{name}'")

        if df.empty:
            raise ValueError("Input DataFrame is empty")

        # Standardize timestamp index
        cleaned_df = df.copy()
        if "timestamp" in cleaned_df.columns and not isinstance(cleaned_df.index, pd.DatetimeIndex):
            cleaned_df["timestamp"] = pd.to_datetime(cleaned_df["timestamp"])
            cleaned_df = cleaned_df.set_index("timestamp")

        feature_frames: List[pd.DataFrame] = [cleaned_df]

        # 1. Calculate Indicators
        for ind in self.indicators:
            try:
                res = ind.calculate(cleaned_df)
                if isinstance(res, pd.Series):
                    feature_frames.append(res.to_frame())
                elif isinstance(res, pd.DataFrame):
                    feature_frames.append(res)
            except Exception as e:
                logger.warning(f"Failed to calculate indicator {ind.__class__.__name__}: {e}")

        # 2. Calculate Market Structure Features
        if self.structure_service is not None:
            try:
                struct_df = self.structure_service.compute_structure_features(cleaned_df)
                feature_frames.append(struct_df)
            except Exception as e:
                logger.warning(f"Failed to calculate market structure features: {e}")

        # 3. Merge All Features
        merged_df = pd.concat(feature_frames, axis=1)

        # 4. Resolve Duplicate Columns
        merged_df = self.deduplicate_columns(merged_df)

        # 5. Extract Metadata and Construct FeatureDataset ORM Model
        start_ts = parse_datetime(merged_df.index.min()) if not merged_df.empty else datetime.now(timezone.utc)
        end_ts = parse_datetime(merged_df.index.max()) if not merged_df.empty else datetime.now(timezone.utc)

        col_names = list(merged_df.columns)
        dataset_orm = FeatureDataset(
            name=name,
            symbol=symbol.upper(),
            timeframe=timeframe,
            start_time=start_ts,
            end_time=end_ts,
            rows_count=len(merged_df),
            cols_count=len(col_names),
            version=version,
            feature_names=col_names,
            feature_matrix_json=merged_df.to_json(date_format="iso"),
        )

        logger.info(f"Generated feature matrix with shape {merged_df.shape} ({len(col_names)} columns)")
        return merged_df, dataset_orm

    def compute_incremental_features(
        self,
        new_df: pd.DataFrame,
        existing_matrix: pd.DataFrame,
        existing_dataset: FeatureDataset,
        warmup_bars: int = 50,
    ) -> Tuple[pd.DataFrame, FeatureDataset]:
        """
        Support incremental feature updates for new incoming candle data.

        Calculates features over a combined window (warmup_bars + new_df) to preserve
        rolling window integrity, then appends new rows to existing matrix.

        Args:
            new_df: New OHLCV rows DataFrame.
            existing_matrix: Previously computed feature matrix DataFrame.
            existing_dataset: Previously generated FeatureDataset ORM model.
            warmup_bars: Number of historical rows to include as indicator warmup buffer.

        Returns:
            Tuple of (updated_full_feature_matrix, updated_FeatureDataset_ORM).
        """
        logger.info(f"Running incremental feature update with {len(new_df)} new bars")

        if new_df.empty:
            return existing_matrix, existing_dataset

        # Standardize index
        new_clean = new_df.copy()
        if "timestamp" in new_clean.columns and not isinstance(new_clean.index, pd.DatetimeIndex):
            new_clean["timestamp"] = pd.to_datetime(new_clean["timestamp"])
            new_clean = new_clean.set_index("timestamp")

        # Combine warmup history with new rows
        history_buffer = existing_matrix.tail(warmup_bars)
        raw_cols = [c for c in ["open", "high", "low", "close", "volume"] if c in history_buffer.columns]
        
        combined_raw = pd.concat([history_buffer[raw_cols], new_clean[raw_cols]])
        combined_raw = combined_raw[~combined_raw.index.duplicated(keep="last")].sort_index()

        # Re-run features over warmup + new rows
        new_features_matrix, _ = self.compute_features(
            combined_raw,
            symbol=existing_dataset.symbol,
            timeframe=existing_dataset.timeframe,
            name=existing_dataset.name,
            version=existing_dataset.version,
        )

        # Filter only new timestamps after existing end_time
        end_time = existing_dataset.end_time
        matrix_idx = new_features_matrix.index

        if hasattr(end_time, "tzinfo") and end_time.tzinfo is not None:
            if matrix_idx.tz is None:
                matrix_idx = matrix_idx.tz_localize("UTC")
            end_time_ts = pd.Timestamp(end_time)
        else:
            if matrix_idx.tz is not None:
                matrix_idx = matrix_idx.tz_localize(None)
            end_time_ts = pd.Timestamp(end_time).tz_localize(None) if getattr(pd.Timestamp(end_time), "tz", None) else pd.Timestamp(end_time)

        new_features_matrix.index = matrix_idx
        new_timestamps_mask = new_features_matrix.index > end_time_ts
        incremental_rows = new_features_matrix[new_timestamps_mask]

        # Ensure timezone consistency before concatenation
        if existing_matrix.index.tz is None and incremental_rows.index.tz is not None:
            incremental_rows.index = incremental_rows.index.tz_localize(None)
        elif existing_matrix.index.tz is not None and incremental_rows.index.tz is None:
            incremental_rows.index = incremental_rows.index.tz_localize("UTC")

        # Append to existing matrix
        updated_matrix = pd.concat([existing_matrix, incremental_rows])
        updated_matrix = self.deduplicate_columns(updated_matrix)

        # Update ORM metadata
        max_idx = updated_matrix.index.max()
        updated_dataset = FeatureDataset(
            id=existing_dataset.id,
            name=existing_dataset.name,
            symbol=existing_dataset.symbol,
            timeframe=existing_dataset.timeframe,
            start_time=existing_dataset.start_time,
            end_time=parse_datetime(max_idx),
            rows_count=len(updated_matrix),
            cols_count=len(updated_matrix.columns),
            version=existing_dataset.version,
            feature_names=list(updated_matrix.columns),
            feature_matrix_json=updated_matrix.to_json(date_format="iso"),
        )

        logger.info(f"Incremental update complete: matrix expanded to {len(updated_matrix)} rows")
        return updated_matrix, updated_dataset

    async def save_features_to_sqlite(self, dataset: FeatureDataset) -> str:
        """
        Store FeatureDataset ORM entity into SQLite database.

        Args:
            dataset: FeatureDataset ORM model instance.

        Returns:
            Saved dataset UUID primary key string.
        """
        if not self.db_manager:
            raise ValueError("DatabaseManager is not configured for FeatureEngine")

        self.db_manager.initialize()

        async with self.db_manager.session() as session:
            session.add(dataset)
            await session.flush()
            await session.refresh(dataset)
            dataset_id = dataset.id

        logger.info(f"Successfully stored FeatureDataset '{dataset.name}' (ID: {dataset_id}) in SQLite database")
        return dataset_id


__all__ = [
    "FeatureEngine",
    "get_default_indicator_pipeline",
]
