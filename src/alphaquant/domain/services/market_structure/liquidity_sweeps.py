"""
AlphaQuant AI - Liquidity Sweeps Detector (Prompt F: Liquidity Sweeps)

Identifies Buy-side and Sell-side Liquidity Sweeps (false breakouts & liquidity traps).
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from alphaquant.domain.services.market_structure.swings import SwingDetector


class LiquiditySweepDetector:
    """
    Detector for Liquidity Sweeps (Buy-side & Sell-side liquidity hunts).

    Attributes:
        pivot_left: Left pivot window for swing detection.
        pivot_right: Right pivot window for swing detection.
    """

    def __init__(self, pivot_left: int = 2, pivot_right: int = 2) -> None:
        self.swing_detector = SwingDetector(left=pivot_left, right=pivot_right)

    def detect(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Detect Bullish (Sell-side) and Bearish (Buy-side) Liquidity Sweeps.

        Args:
            df: DataFrame containing 'high', 'low', 'close' columns.

        Returns:
            DataFrame containing 'sweep_bull', 'sweep_bear', 'sweep_level'.
        """
        for col in ["high", "low", "close"]:
            if col not in df.columns:
                raise KeyError(f"Column '{col}' not found in DataFrame")

        swings = self.swing_detector.detect(df)
        high = df["high"].values
        low = df["low"].values
        close = df["close"].values
        n = len(df)

        sweep_bull = np.zeros(n, dtype=int)
        sweep_bear = np.zeros(n, dtype=int)
        sweep_level = np.full(n, np.nan)

        recent_swing_highs: list[float] = []
        recent_swing_lows: list[float] = []

        for i in range(n):
            if swings["is_swing_high"].iloc[i] == 1:
                recent_swing_highs.append(float(swings["swing_high_price"].iloc[i]))
            if swings["is_swing_low"].iloc[i] == 1:
                recent_swing_lows.append(float(swings["swing_low_price"].iloc[i]))

            # Keep only last 5 swing levels
            recent_swing_highs = recent_swing_highs[-5:]
            recent_swing_lows = recent_swing_lows[-5:]

            # Check Bullish Sweep (Sell-side Liquidity Hunt): Low spikes below Swing Low, Close reclaims above
            for sl in recent_swing_lows:
                if low[i] < sl and close[i] > sl:
                    sweep_bull[i] = 1
                    sweep_level[i] = sl
                    break

            # Check Bearish Sweep (Buy-side Liquidity Hunt): High spikes above Swing High, Close rejects below
            for sh in recent_swing_highs:
                if high[i] > sh and close[i] < sh:
                    sweep_bear[i] = 1
                    sweep_level[i] = sh
                    break

        res_df = pd.DataFrame(
            {
                "sweep_bull": sweep_bull,
                "sweep_bear": sweep_bear,
                "sweep_level": sweep_level,
            },
            index=df.index,
        )
        return res_df


__all__ = ["LiquiditySweepDetector"]
