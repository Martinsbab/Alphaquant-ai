"""
AlphaQuant AI - Change of Character (CHOCH) Detector (Prompt C: CHOCH)

Identifies Change of Character (CHOCH) trend reversal events when price breaks
counter-trend swing boundaries.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from alphaquant.domain.services.market_structure.swings import SwingDetector


class CHOCHDetector:
    """
    Detector for Change of Character (CHOCH) structural reversal events.

    Attributes:
        pivot_left: Left pivot window for swing detection.
        pivot_right: Right pivot window for swing detection.
    """

    def __init__(self, pivot_left: int = 2, pivot_right: int = 2) -> None:
        self.swing_detector = SwingDetector(left=pivot_left, right=pivot_right)

    def detect(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Detect Bullish and Bearish Change of Character (CHOCH) events.

        Args:
            df: DataFrame containing 'high', 'low', 'close' columns.

        Returns:
            DataFrame containing 'choch_bull', 'choch_bear', 'choch_level'.
        """
        for col in ["high", "low", "close"]:
            if col not in df.columns:
                raise KeyError(f"Column '{col}' not found in DataFrame")

        swings = self.swing_detector.detect(df)
        close = df["close"].values
        n = len(df)

        choch_bull = np.zeros(n, dtype=int)
        choch_bear = np.zeros(n, dtype=int)
        choch_level = np.full(n, np.nan)

        trend = 0  # +1 = Bullish, -1 = Bearish
        last_swing_high = np.nan
        last_swing_low = np.nan

        for i in range(n):
            if swings["is_swing_high"].iloc[i] == 1:
                last_swing_high = swings["swing_high_price"].iloc[i]
            if swings["is_swing_low"].iloc[i] == 1:
                last_swing_low = swings["swing_low_price"].iloc[i]

            # Bullish CHOCH: in downtrend or neutral, close breaks above last swing high
            if trend <= 0 and not np.isnan(last_swing_high) and close[i] > last_swing_high:
                choch_bull[i] = 1
                choch_level[i] = last_swing_high
                trend = 1  # Switch trend to bullish
                last_swing_high = np.nan

            # Bearish CHOCH: in uptrend or neutral, close breaks below last swing low
            elif trend >= 0 and not np.isnan(last_swing_low) and close[i] < last_swing_low:
                choch_bear[i] = 1
                choch_level[i] = last_swing_low
                trend = -1  # Switch trend to bearish
                last_swing_low = np.nan

        res_df = pd.DataFrame(
            {
                "choch_bull": choch_bull,
                "choch_bear": choch_bear,
                "choch_level": choch_level,
            },
            index=df.index,
        )
        return res_df


__all__ = ["CHOCHDetector"]
