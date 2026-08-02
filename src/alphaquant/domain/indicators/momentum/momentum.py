"""
AlphaQuant AI - Momentum Indicator

Calculates simple price difference momentum over N periods.

Formula:
    Momentum_t = Price_t - Price_{t-N}
"""

from __future__ import annotations

from typing import Union
import pandas as pd

from alphaquant.domain.indicators.trend.base import BaseIndicator


class Momentum(BaseIndicator):
    r"""
    Momentum technical indicator.

    Mathematical Formula:
        \text{Momentum}_t = P_t - P_{t-N}

    Attributes:
        period: Lookback period N (default: 14).
    """

    def __init__(self, period: int = 14) -> None:
        super().__init__(period=period)

    def calculate(
        self, data: Union[pd.Series, pd.DataFrame], price_col: str = "close"
    ) -> pd.Series:
        """
        Calculate Momentum over input price series or DataFrame.

        Args:
            data: Input pandas Series or DataFrame.
            price_col: Column name if data is a DataFrame (default: 'close').

        Returns:
            Pandas Series containing momentum values.
        """
        if isinstance(data, pd.DataFrame):
            if price_col not in data.columns:
                raise KeyError(f"Column '{price_col}' not found in DataFrame")
            series = data[price_col]
        elif isinstance(data, pd.Series):
            series = data
        else:
            raise TypeError(f"Expected pandas Series or DataFrame, got {type(data)}")

        mom_series = series.diff(self.period)
        mom_series.name = f"MOM_{self.period}"
        return mom_series


__all__ = ["Momentum"]
