"""
AlphaQuant AI - Simple Moving Average (SMA) Indicator

Calculates the arithmetic moving average over a rolling window.

Formula:
    SMA_t = (1 / N) * sum_{i=0}^{N-1} P_{t-i}
"""

from __future__ import annotations

from typing import Union
import pandas as pd

from alphaquant.domain.indicators.trend.base import BaseIndicator


class SMA(BaseIndicator):
    r"""
    Simple Moving Average (SMA) technical indicator.

    Mathematical Formula:
        SMA_t = (1 / N) * \sum_{i=0}^{N-1} Price_{t-i}

    Attributes:
        period: Rolling window length N (default: 20).
    """

    def __init__(self, period: int = 20) -> None:
        super().__init__(period=period)

    def calculate(
        self, data: Union[pd.Series, pd.DataFrame], price_col: str = "close"
    ) -> pd.Series:
        """
        Calculate Simple Moving Average (SMA) over input price series or DataFrame.

        Args:
            data: Input pandas Series of prices or DataFrame containing price_col.
            price_col: Column name to use if data is a DataFrame (default: 'close').

        Returns:
            Pandas Series containing calculated SMA values.

        Raises:
            KeyError: If price_col is not present in input DataFrame.
            TypeError: If input data is not a pandas Series or DataFrame.
        """
        if isinstance(data, pd.DataFrame):
            if price_col not in data.columns:
                raise KeyError(f"Column '{price_col}' not found in DataFrame")
            series = data[price_col]
        elif isinstance(data, pd.Series):
            series = data
        else:
            raise TypeError(f"Expected pandas Series or DataFrame, got {type(data)}")

        sma_series = series.rolling(window=self.period, min_periods=self.period).mean()
        sma_series.name = f"SMA_{self.period}"
        return sma_series


__all__ = ["SMA"]
