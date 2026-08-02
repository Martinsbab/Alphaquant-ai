"""
AlphaQuant AI - Break of Structure (BOS) Detector (Prompt B: BOS)

Identifies trend continuation Break of Structure (BOS) events when price closes
beyond established swing high or swing low levels.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from alphaquant.domain.services.market_structure.swings import SwingDetector


class BOSDetector:
    """
    Detector for Break of Structure (BOS) trend continuation events.

    Attributes:
        pivot_left: Left pivot window for swing detection.
        pivot_right: Right pivot window for swing detection.
    """

    def __init__(self, pivot_left: int = 2, pivot_right: int = 2) -> None:
        self.swing_detector = SwingDetector(left=pivot_left, right=pivot_right)

    def detect(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Detect Bullish and Bearish Break of Structure events.

        Args:
            df: DataFrame containing 'high', 'low', 'close' columns.

        Returns:
            DataFrame containing 'bos_bull', 'bos_bear', 'bos_level'.
        """
        for col in ["high", "low", "close"]:
            if col not in df.columns:
                raise KeyError(f"Column '{col}' not found in DataFrame")

        swings = self.swing_detector.detect(df)
        close = df["close"].values
        n = len(df)

        bos_bull = np.zeros(n, dtype=int)
        bos_bear = np.zeros(n, dtype=int)
        bos_level = np.full(n, np.nan)

        last_swing_high = np.nan
        last_swing_low = np.nan

        for i in range(n):
            if swings["is_swing_high"].iloc[i] == 1:
                last_swing_high = swings["swing_high_price"].iloc[i]
            if swings["is_swing_low"].iloc[i] == 1:
                last_swing_low = swings["swing_low_price"].iloc[i]

            # Bullish BOS: close breaks above last swing high
            if not np.isnan(last_swing_high) and close[i] > last_swing_high:
                bos_bull[i] = 1
                bos_level[i] = last_swing_high
                # Reset last_swing_high after broken to prevent duplicate BOS triggers
                last_swing_high = np.nan

            # Bearish BOS: close breaks below last swing low
            elif not np.isnan(last_swing_low) and close[i] < last_swing_low:
                bos_bear[i] = 1
                bos_level[i] = last_swing_low
                # Reset last_swing_low after broken
                last_swing_low = np.nan

        res_df = pd.DataFrame(
            {
                "bos_bull": bos_bull,
                "bos_bear": bos_bear,
                "bos_level": bos_level,
            },
            index=df.index,
        )
        return res_df


__all__ = ["BOSDetector"]
