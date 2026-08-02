"""
AlphaQuant AI - Moving Average Convergence Divergence (MACD) Indicator

Calculates trend direction, momentum, and signal crossover lines.

Formulas:
    MACD_Line = EMA(Price, fast_period) - EMA(Price, slow_period)
    Signal_Line = EMA(MACD_Line, signal_period)
    Histogram = MACD_Line - Signal_Line
"""

from __future__ import annotations

from typing import Union
import pandas as pd

from alphaquant.domain.indicators.trend.base import BaseIndicator


class MACD(BaseIndicator):
    r"""
    Moving Average Convergence Divergence (MACD) momentum indicator.

    Mathematical Formulas:
        \text{MACD\_Line} = \text{EMA}(P, \text{fast}) - \text{EMA}(P, \text{slow})
        \text{Signal\_Line} = \text{EMA}(\text{MACD\_Line}, \text{signal})
        \text{Histogram} = \text{MACD\_Line} - \text{Signal\_Line}

    Attributes:
        fast_period: Fast EMA period (default: 12).
        slow_period: Slow EMA period (default: 26).
        signal_period: Signal EMA period (default: 9).
    """

    def __init__(self, fast_period: int = 12, slow_period: int = 26, signal_period: int = 9) -> None:
        if fast_period >= slow_period:
            raise ValueError(f"fast_period ({fast_period}) must be strictly less than slow_period ({slow_period})")
        super().__init__(period=slow_period)
        self.fast_period = fast_period
        self.slow_period = slow_period
        self.signal_period = signal_period

    def calculate(
        self, data: Union[pd.Series, pd.DataFrame], price_col: str = "close"
    ) -> pd.DataFrame:
        """
        Calculate MACD line, Signal line, and Histogram.

        Args:
            data: Input pandas Series or DataFrame.
            price_col: Column name if data is a DataFrame (default: 'close').

        Returns:
            Pandas DataFrame containing 'MACD', 'SIGNAL', and 'HIST'.
        """
        if isinstance(data, pd.DataFrame):
            if price_col not in data.columns:
                raise KeyError(f"Column '{price_col}' not found in DataFrame")
            series = data[price_col]
        elif isinstance(data, pd.Series):
            series = data
        else:
            raise TypeError(f"Expected pandas Series or DataFrame, got {type(data)}")

        fast_ema = series.ewm(span=self.fast_period, adjust=False, min_periods=self.fast_period).mean()
        slow_ema = series.ewm(span=self.slow_period, adjust=False, min_periods=self.slow_period).mean()

        macd_line = fast_ema - slow_ema
        signal_line = macd_line.ewm(span=self.signal_period, adjust=False, min_periods=self.signal_period).mean()
        histogram = macd_line - signal_line

        suffix = f"_{self.fast_period}_{self.slow_period}_{self.signal_period}"
        res_df = pd.DataFrame(
            {
                f"MACD{suffix}": macd_line,
                f"SIGNAL{suffix}": signal_line,
                f"HIST{suffix}": histogram,
            },
            index=series.index,
        )

        return res_df


__all__ = ["MACD"]
