"""
AlphaQuant AI - Exponential Moving Average (EMA) Indicator

Calculates exponentially weighted moving average applying greater weight to recent prices.

Formula:
    alpha = 2 / (N + 1)
    EMA_t = Price_t * alpha + EMA_{t-1} * (1 - alpha)
"""

from __future__ import annotations

from typing import Union
import pandas as pd

from alphaquant.domain.indicators.trend.base import BaseIndicator


class EMA(BaseIndicator):
    """
    Exponential Moving Average (EMA) technical indicator.

    Mathematical Formula:
        alpha = 2 / (N + 1)
        EMA_t = Price_t * alpha + EMA_{t-1} * (1 - alpha)

    Attributes:
        period: Exponential smoothing period N (default: 20).
        adjust: If True, uses adjusted weights for initial periods (default: False).
    """

    def __init__(self, period: int = 20, adjust: bool = False) -> None:
        super().__init__(period=period)
        self.adjust = adjust

    def calculate(
        self, data: Union[pd.Series, pd.DataFrame], price_col: str = "close"
    ) -> pd.Series:
        """
        Calculate Exponential Moving Average (EMA) over input price data.

        Args:
            data: Input pandas Series of prices or DataFrame containing price_col.
            price_col: Column name if data is a DataFrame (default: 'close').

        Returns:
            Pandas Series containing calculated EMA values.

        Raises:
            KeyError: If price_col is not found in input DataFrame.
            TypeError: If input data type is invalid.
        """
        if isinstance(data, pd.DataFrame):
            if price_col not in data.columns:
                raise KeyError(f"Column '{price_col}' not found in DataFrame")
            series = data[price_col]
        elif isinstance(data, pd.Series):
            series = data
        else:
            raise TypeError(f"Expected pandas Series or DataFrame, got {type(data)}")

        ema_series = series.ewm(span=self.period, adjust=self.adjust, min_periods=self.period).mean()
        ema_series.name = f"EMA_{self.period}"
        return ema_series


__all__ = ["EMA"]
