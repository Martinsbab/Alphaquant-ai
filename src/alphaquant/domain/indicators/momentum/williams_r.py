"""
AlphaQuant AI - Williams %R Indicator

Calculates momentum measuring overbought and oversold levels bounded between -100 and 0.

Formula:
    Williams_%R = -100 * (Max(High, N) - Close_t) / (Max(High, N) - Min(Low, N))
"""

from __future__ import annotations

import pandas as pd

from alphaquant.domain.indicators.trend.base import BaseIndicator


class WilliamsR(BaseIndicator):
    r"""
    Williams %R technical indicator.

    Mathematical Formula:
        \%R_t = -100 \cdot \frac{\max_{N}(H) - C_t}{\max_{N}(H) - \min_{N}(L)}

    Attributes:
        period: Lookback window period N (default: 14).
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
        Calculate Williams %R line.

        Args:
            data: Input pandas DataFrame with high, low, close columns.
            high_col: High price column name (default: 'high').
            low_col: Low price column name (default: 'low').
            close_col: Close price column name (default: 'close').

        Returns:
            Pandas Series containing Williams %R values bounded [-100, 0].
        """
        if not isinstance(data, pd.DataFrame):
            raise TypeError(f"WilliamsR requires a pandas DataFrame, got {type(data)}")

        for col in [high_col, low_col, close_col]:
            if col not in data.columns:
                raise KeyError(f"Required column '{col}' not found in DataFrame")

        high = data[high_col]
        low = data[low_col]
        close = data[close_col]

        highest_high = high.rolling(window=self.period, min_periods=self.period).max()
        lowest_low = low.rolling(window=self.period, min_periods=self.period).min()

        denom = highest_high - lowest_low
        williams_series = -100.0 * ((highest_high - close) / denom)
        williams_series.name = f"WILLR_{self.period}"
        return williams_series


__all__ = ["WilliamsR"]
