"""
AlphaQuant AI - Average True Range (ATR) Indicator

Calculates volatility based on true range smoothed over N periods.

Formulas:
    TR_t = max(High_t - Low_t, |High_t - Close_{t-1}|, |Low_t - Close_{t-1}|)
    ATR_t = Wilder_Smooth(TR, N)
"""

from __future__ import annotations

import pandas as pd

from alphaquant.domain.indicators.trend.base import BaseIndicator


class ATR(BaseIndicator):
    r"""
    Average True Range (ATR) volatility indicator.

    Mathematical Formula:
        TR_t = \max(H_t - L_t, |H_t - C_{t-1}|, |L_t - C_{t-1}|)
        \text{ATR}_t = \text{WilderSmooth}(TR, N)

    Attributes:
        period: Smoothing period N (default: 14).
    """

    def __init__(self, period: int = 14) -> None:
        super().__init__(period=period)

    def calculate(
        self,
        data: pd.DataFrame,
        high_col: str = "high",
        low_col: str = "low",
        close_col: str = "close",
    ) -> pd.Series:
        """
        Calculate Average True Range (ATR) series.

        Args:
            data: Input pandas DataFrame containing high, low, close columns.
            high_col: High price column name (default: 'high').
            low_col: Low price column name (default: 'low').
            close_col: Close price column name (default: 'close').

        Returns:
            Pandas Series containing ATR values.
        """
        if not isinstance(data, pd.DataFrame):
            raise TypeError(f"ATR requires a pandas DataFrame, got {type(data)}")

        for col in [high_col, low_col, close_col]:
            if col not in data.columns:
                raise KeyError(f"Required column '{col}' not found in DataFrame")

        high = data[high_col]
        low = data[low_col]
        close = data[close_col]
        prev_close = close.shift(1)

        tr1 = high - low
        tr2 = (high - prev_close).abs()
        tr3 = (low - prev_close).abs()
        tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)

        alpha = 1.0 / self.period
        atr_series = tr.ewm(alpha=alpha, adjust=False, min_periods=self.period).mean()
        atr_series.name = f"ATR_{self.period}"
        return atr_series


__all__ = ["ATR"]
