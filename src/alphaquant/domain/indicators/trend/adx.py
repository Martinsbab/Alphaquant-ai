"""
AlphaQuant AI - Average Directional Index (ADX) Indicator

Calculates trend strength using Average Directional Index (ADX), +DI, and -DI lines.

Formulas:
    TR_t = max(H_t - L_t, |H_t - C_{t-1}|, |L_t - C_{t-1}|)
    +DM_t = H_t - H_{t-1} if (H_t - H_{t-1} > L_{t-1} - L_t and H_t - H_{t-1} > 0) else 0
    -DM_t = L_{t-1} - L_t if (L_{t-1} - L_t > H_t - H_{t-1} and L_{t-1} - L_t > 0) else 0
    Wilder Smoothing: Smooth_t = Smooth_{t-1} - (Smooth_{t-1} / N) + Value_t
    +DI_t = 100 * (Smoothed +DM / ATR_t)
    -DI_t = 100 * (Smoothed -DM / ATR_t)
    DX_t = 100 * (|+DI - -DI| / (+DI + -DI))
    ADX_t = Wilder_Smooth(DX_t, N)
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from alphaquant.domain.indicators.trend.base import BaseIndicator


class ADX(BaseIndicator):
    """
    Average Directional Index (ADX) technical indicator.

    Computes ADX trend strength along with Plus Directional Indicator (+DI)
    and Minus Directional Indicator (-DI).

    Attributes:
        period: Smoothing period N (default: 14).
    """

    def __init__(self, period: int = 14) -> None:
        super().__init__(period=period)

    def _wilder_smooth(self, series: pd.Series, period: int) -> pd.Series:
        """
        Apply Wilder's Exponential Smoothing to a series.

        Formula:
            Smooth_t = Smooth_{t-1} * (period - 1) / period + Value_t
        """
        smoothed = series.copy()
        alpha = 1.0 / period
        return smoothed.ewm(alpha=alpha, adjust=False).mean()

    def calculate(
        self,
        data: pd.DataFrame,
        high_col: str = "high",
        low_col: str = "low",
        close_col: str = "close",
    ) -> pd.DataFrame:
        """
        Calculate ADX, +DI, and -DI over input High/Low/Close DataFrame.

        Args:
            data: Input pandas DataFrame with high, low, close columns.
            high_col: High price column name (default: 'high').
            low_col: Low price column name (default: 'low').
            close_col: Close price column name (default: 'close').

        Returns:
            Pandas DataFrame containing 'adx', 'plus_di', and 'minus_di'.

        Raises:
            KeyError: If required columns are missing.
            TypeError: If input data is not a DataFrame.
        """
        if not isinstance(data, pd.DataFrame):
            raise TypeError(f"ADX requires a pandas DataFrame, got {type(data)}")

        for col in [high_col, low_col, close_col]:
            if col not in data.columns:
                raise KeyError(f"Required column '{col}' not found in DataFrame")

        high = data[high_col]
        low = data[low_col]
        close = data[close_col]
        prev_close = close.shift(1)

        # 1. True Range (TR)
        tr1 = high - low
        tr2 = (high - prev_close).abs()
        tr3 = (low - prev_close).abs()
        tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)

        # 2. Directional Movement (+DM, -DM)
        up_move = high - high.shift(1)
        down_move = low.shift(1) - low

        plus_dm = np.where((up_move > down_move) & (up_move > 0), up_move, 0.0)
        minus_dm = np.where((down_move > up_move) & (down_move > 0), down_move, 0.0)

        plus_dm_series = pd.Series(plus_dm, index=data.index)
        minus_dm_series = pd.Series(minus_dm, index=data.index)

        # 3. Wilder Smoothing for ATR, +DM, -DM
        atr = self._wilder_smooth(tr, self.period)
        plus_dm_smooth = self._wilder_smooth(plus_dm_series, self.period)
        minus_dm_smooth = self._wilder_smooth(minus_dm_series, self.period)

        # 4. Directional Indicators (+DI, -DI)
        plus_di = 100.0 * (plus_dm_smooth / atr)
        minus_di = 100.0 * (minus_dm_smooth / atr)

        # Replace division by zero NaNs
        di_sum = plus_di + minus_di
        di_diff = (plus_di - minus_di).abs()

        # 5. Directional Index (DX)
        dx = np.where(di_sum == 0, 0.0, 100.0 * (di_diff / di_sum))
        dx_series = pd.Series(dx, index=data.index)

        # 6. ADX (Smoothed DX)
        adx_series = self._wilder_smooth(dx_series, self.period)

        res_df = pd.DataFrame(
            {
                f"ADX_{self.period}": adx_series,
                f"PLUS_DI_{self.period}": plus_di,
                f"MINUS_DI_{self.period}": minus_di,
            },
            index=data.index,
        )

        return res_df


__all__ = ["ADX"]
