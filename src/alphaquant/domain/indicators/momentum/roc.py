"""
AlphaQuant AI - Rate of Change (ROC) Indicator

Calculates percentage rate of change over N periods.

Formula:
    ROC_t = ((Price_t - Price_{t-N}) / Price_{t-N}) * 100
"""

from __future__ import annotations

from typing import Union
import pandas as pd

from alphaquant.domain.indicators.trend.base import BaseIndicator


class ROC(BaseIndicator):
    r"""
    Rate of Change (ROC) technical indicator.

    Mathematical Formula:
        \text{ROC}_t = \frac{P_t - P_{t-N}}{P_{t-N}} \cdot 100

    Attributes:
        period: Lookback period N (default: 14).
    """

    def __init__(self, period: int = 14) -> None:
        super().__init__(period=period)

    def calculate(
        self, data: Union[pd.Series, pd.DataFrame], price_col: str = "close"
    ) -> pd.Series:
        """
        Calculate Rate of Change (ROC) over input price data.

        Args:
            data: Input pandas Series or DataFrame.
            price_col: Column name if data is a DataFrame (default: 'close').

        Returns:
            Pandas Series containing percentage ROC values.
        """
        if isinstance(data, pd.DataFrame):
            if price_col not in data.columns:
                raise KeyError(f"Column '{price_col}' not found in DataFrame")
            series = data[price_col]
        elif isinstance(data, pd.Series):
            series = data
        else:
            raise TypeError(f"Expected pandas Series or DataFrame, got {type(data)}")

        roc_series = series.pct_change(self.period) * 100.0
        roc_series.name = f"ROC_{self.period}"
        return roc_series


__all__ = ["ROC"]
