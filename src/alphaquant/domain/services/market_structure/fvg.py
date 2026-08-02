"""
AlphaQuant AI - Fair Value Gap (FVG) Detector (Prompt E: Fair Value Gaps)

Identifies 3-bar Fair Value Gaps (Bullish FVG & Bearish FVG) and gap price boundaries.
"""

from __future__ import annotations

import numpy as np
import pandas as pd


class FairValueGapDetector:
    """
    Detector for Fair Value Gap (FVG) 3-bar price imbalances.

    Attributes:
        min_gap_pct: Minimum gap size threshold as a percentage decimal (default: 0.0005).
    """

    def __init__(self, min_gap_pct: float = 0.0005) -> None:
        self.min_gap_pct = min_gap_pct

    def detect(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Detect Bullish and Bearish Fair Value Gaps.

        Args:
            df: DataFrame containing 'high' and 'low' columns.

        Returns:
            DataFrame containing 'fvg_bull', 'fvg_bear', 'fvg_top', 'fvg_bottom'.
        """
        for col in ["high", "low"]:
            if col not in df.columns:
                raise KeyError(f"Column '{col}' not found in DataFrame")

        high = df["high"].values
        low = df["low"].values
        n = len(df)

        fvg_bull = np.zeros(n, dtype=int)
        fvg_bear = np.zeros(n, dtype=int)
        fvg_top = np.full(n, np.nan)
        fvg_bottom = np.full(n, np.nan)

        for i in range(2, n):
            candle0_high = high[i - 2]
            candle0_low = low[i - 2]

            candle2_high = high[i]
            candle2_low = low[i]

            # Bullish FVG: low[i] > high[i-2]
            gap_bull_size = (candle2_low - candle0_high) / candle0_high
            if gap_bull_size >= self.min_gap_pct:
                fvg_bull[i] = 1
                fvg_top[i] = candle2_low
                fvg_bottom[i] = candle0_high

            # Bearish FVG: high[i] < low[i-2]
            gap_bear_size = (candle0_low - candle2_high) / candle0_low
            if gap_bear_size >= self.min_gap_pct:
                fvg_bear[i] = 1
                fvg_top[i] = candle0_low
                fvg_bottom[i] = candle2_high

        res_df = pd.DataFrame(
            {
                "fvg_bull": fvg_bull,
                "fvg_bear": fvg_bear,
                "fvg_top": fvg_top,
                "fvg_bottom": fvg_bottom,
            },
            index=df.index,
        )
        return res_df


__all__ = ["FairValueGapDetector"]
