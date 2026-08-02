"""
AlphaQuant AI - Order Blocks Detector (Prompt D: Order Blocks)

Identifies institutional Order Blocks (Bullish OB & Bearish OB) preceding strong directional displacement.
"""

from __future__ import annotations

import numpy as np
import pandas as pd


class OrderBlockDetector:
    """
    Detector for Bullish and Bearish Order Block supply/demand zones.

    Attributes:
        lookback: Lookahead displacement check window (default: 3).
        min_impulse_ratio: Minimum ratio of impulse movement relative to average ATR/range (default: 1.2).
    """

    def __init__(self, lookback: int = 3, min_impulse_ratio: float = 1.2) -> None:
        self.lookback = lookback
        self.min_impulse_ratio = min_impulse_ratio

    def detect(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Detect Bullish and Bearish Order Blocks.

        Args:
            df: DataFrame containing 'open', 'high', 'low', 'close' columns.

        Returns:
            DataFrame containing 'ob_bull', 'ob_bear', 'ob_top', 'ob_bottom'.
        """
        for col in ["open", "high", "low", "close"]:
            if col not in df.columns:
                raise KeyError(f"Column '{col}' not found in DataFrame")

        open_p = df["open"].values
        high = df["high"].values
        low = df["low"].values
        close = df["close"].values
        n = len(df)

        ob_bull = np.zeros(n, dtype=int)
        ob_bear = np.zeros(n, dtype=int)
        ob_top = np.full(n, np.nan)
        ob_bottom = np.full(n, np.nan)

        candle_body = np.abs(close - open_p)
        avg_body = pd.Series(candle_body).rolling(window=20, min_periods=1).mean().values

        for i in range(n - self.lookback):
            is_down_candle = close[i] < open_p[i]
            is_up_candle = close[i] > open_p[i]

            # Measure impulse over lookback window
            future_close = close[i + self.lookback]
            displacement = future_close - close[i]

            # Bullish Order Block
            if is_down_candle and displacement > (avg_body[i] * self.min_impulse_ratio):
                ob_bull[i] = 1
                ob_top[i] = high[i]
                ob_bottom[i] = low[i]

            # Bearish Order Block
            elif is_up_candle and (-displacement) > (avg_body[i] * self.min_impulse_ratio):
                ob_bear[i] = 1
                ob_top[i] = high[i]
                ob_bottom[i] = low[i]

        res_df = pd.DataFrame(
            {
                "ob_bull": ob_bull,
                "ob_bear": ob_bear,
                "ob_top": ob_top,
                "ob_bottom": ob_bottom,
            },
            index=df.index,
        )
        return res_df


__all__ = ["OrderBlockDetector"]
