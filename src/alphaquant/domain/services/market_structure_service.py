"""
AlphaQuant AI - Market Structure Detection Service

Service for identifying price action market structure features:
- Swing Highs and Swing Lows (pivot points)
- Fair Value Gaps (FVG Bullish / Bearish)
- Order Blocks (Bullish / Bearish)
- Liquidity Sweeps
"""

from __future__ import annotations

from typing import Tuple

from typing import List, Optional
import numpy as np
import pandas as pd

from alphaquant.infrastructure.persistence.database.market_data_models import MarketStructure


class MarketStructureService:
    """
    Domain service for analyzing market structure events and generating structural features.
    """

    def __init__(self, pivot_left: int = 2, pivot_right: int = 2) -> None:
        self.pivot_left = pivot_left
        self.pivot_right = pivot_right

    def detect_swings(self, df: pd.DataFrame) -> Tuple[pd.Series, pd.Series]:
        """
        Detect Swing Highs and Swing Lows.

        Args:
            df: DataFrame containing 'high' and 'low' columns.

        Returns:
            Tuple of (is_swing_high_Series, is_swing_low_Series).
        """
        high = df["high"].values
        low = df["low"].values
        n = len(df)

        is_swing_high = np.zeros(n, dtype=bool)
        is_swing_low = np.zeros(n, dtype=bool)

        for i in range(self.pivot_left, n - self.pivot_right):
            # Check swing high
            left_highs = high[i - self.pivot_left : i]
            right_highs = high[i + 1 : i + 1 + self.pivot_right]
            if (high[i] > left_highs).all() and (high[i] >= right_highs).all():
                is_swing_high[i] = True

            # Check swing low
            left_lows = low[i - self.pivot_left : i]
            right_lows = low[i + 1 : i + 1 + self.pivot_right]
            if (low[i] < left_lows).all() and (low[i] <= right_lows).all():
                is_swing_low[i] = True

        return (
            pd.Series(is_swing_high, index=df.index, name="is_swing_high"),
            pd.Series(is_swing_low, index=df.index, name="is_swing_low"),
        )

    def detect_fair_value_gaps(self, df: pd.DataFrame, min_gap_pct: float = 0.001) -> Tuple[pd.Series, pd.Series]:
        """
        Detect Bullish and Bearish Fair Value Gaps (FVG 3-bar imbalance).

        Bullish FVG: Low of candle i > High of candle i-2.
        Bearish FVG: High of candle i < Low of candle i-2.

        Args:
            df: DataFrame with 'high' and 'low' columns.
            min_gap_pct: Minimum price gap threshold as percentage.

        Returns:
            Tuple of (fvg_bull_Series, fvg_bear_Series).
        """
        high = df["high"]
        low = df["low"]

        prev_high = high.shift(2)
        prev_low = low.shift(2)

        # Bullish FVG
        bull_gap = (low - prev_high) / prev_high
        fvg_bull = (bull_gap > min_gap_pct).fillna(False)

        # Bearish FVG
        bear_gap = (prev_low - high) / prev_low
        fvg_bear = (bear_gap > min_gap_pct).fillna(False)

        fvg_bull.name = "fvg_bull"
        fvg_bear.name = "fvg_bear"
        return fvg_bull, fvg_bear

    def detect_order_blocks(self, df: pd.DataFrame) -> Tuple[pd.Series, pd.Series]:
        """
        Detect Bullish and Bearish Order Blocks.

        Bullish Order Block: Last down candle before strong upward impulse.
        Bearish Order Block: Last up candle before strong downward impulse.

        Args:
            df: DataFrame with 'open', 'close', 'high', 'low' columns.

        Returns:
            Tuple of (ob_bull_Series, ob_bear_Series).
        """
        close = df["close"]
        open_p = df["open"]

        is_down_candle = close < open_p
        is_up_candle = close > open_p

        # 2-bar impulse move
        strong_up_move = (close.shift(-1) > open_p.shift(-1)) & (close.shift(-2) > open_p.shift(-2))
        strong_down_move = (close.shift(-1) < open_p.shift(-1)) & (close.shift(-2) < open_p.shift(-2))

        ob_bull = (is_down_candle & strong_up_move).fillna(False)
        ob_bear = (is_up_candle & strong_down_move).fillna(False)

        ob_bull.name = "ob_bull"
        ob_bear.name = "ob_bear"
        return ob_bull, ob_bear

    def compute_structure_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Compute full set of market structure feature columns.

        Args:
            df: Input DataFrame.

        Returns:
            DataFrame containing structural boolean and float features.
        """
        swing_high, swing_low = self.detect_swings(df)
        fvg_bull, fvg_bear = self.detect_fair_value_gaps(df)
        ob_bull, ob_bear = self.detect_order_blocks(df)

        struct_df = pd.DataFrame(
            {
                "is_swing_high": swing_high.astype(int),
                "is_swing_low": swing_low.astype(int),
                "fvg_bull": fvg_bull.astype(int),
                "fvg_bear": fvg_bear.astype(int),
                "ob_bull": ob_bull.astype(int),
                "ob_bear": ob_bear.astype(int),
            },
            index=df.index,
        )

        return struct_df


__all__ = ["MarketStructureService"]
