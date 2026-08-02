"""
AlphaQuant AI - Swing Points Detector (Prompt A: Swings)

Identifies pivot Swing Highs and Swing Lows over a specified left/right bar window.
"""

from __future__ import annotations

from typing import Tuple
import numpy as np
import pandas as pd


class SwingDetector:
    """
    Detector for Swing High and Swing Low pivot points.

    Attributes:
        left: Left lookback window bars (default: 2).
        right: Right lookahead window bars (default: 2).
    """

    def __init__(self, left: int = 2, right: int = 2) -> None:
        if left <= 0 or right <= 0:
            raise ValueError("left and right pivot windows must be positive integers")
        self.left = left
        self.right = right

    def detect(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Detect Swing Highs and Swing Lows in DataFrame.

        Args:
            df: DataFrame containing 'high' and 'low' columns.

        Returns:
            DataFrame containing 'is_swing_high', 'is_swing_low', 'swing_high_price', 'swing_low_price'.
        """
        if "high" not in df.columns or "low" not in df.columns:
            raise KeyError("DataFrame must contain 'high' and 'low' columns")

        high = df["high"].values
        low = df["low"].values
        n = len(df)

        is_sh = np.zeros(n, dtype=int)
        is_sl = np.zeros(n, dtype=int)
        sh_price = np.full(n, np.nan)
        sl_price = np.full(n, np.nan)

        for i in range(self.left, n - self.right):
            l_highs = high[i - self.left : i]
            r_highs = high[i + 1 : i + 1 + self.right]
            if (high[i] > l_highs).all() and (high[i] >= r_highs).all():
                is_sh[i] = 1
                sh_price[i] = high[i]

            l_lows = low[i - self.left : i]
            r_lows = low[i + 1 : i + 1 + self.right]
            if (low[i] < l_lows).all() and (low[i] <= r_lows).all():
                is_sl[i] = 1
                sl_price[i] = low[i]

        res_df = pd.DataFrame(
            {
                "is_swing_high": is_sh,
                "is_swing_low": is_sl,
                "swing_high_price": sh_price,
                "swing_low_price": sl_price,
            },
            index=df.index,
        )
        return res_df


__all__ = ["SwingDetector"]
