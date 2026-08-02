"""
AlphaQuant AI - Historical Volatility (HV) Indicator

Calculates annualized standard deviation of log price returns over N periods.

Formulas:
    Log_Return_t = ln(Price_t / Price_{t-1})
    HV_t = StdDev(Log_Return, N) * sqrt(annual_periods)
"""

from __future__ import annotations

from typing import Union
import numpy as np
import pandas as pd

from alphaquant.domain.indicators.trend.base import BaseIndicator


class HistoricalVolatility(BaseIndicator):
    r"""
    Historical Volatility (HV) technical indicator.

    Mathematical Formula:
        r_t = \ln\left(\frac{P_t}{P_{t-1}}\right)
        \text{HV}_t = \sigma_N(r) \cdot \sqrt{\text{annual\_periods}}

    Attributes:
        period: Rolling window period N (default: 20).
        annual_periods: Trading periods per year for annualizing (default: 252 for daily).
    """

    def __init__(self, period: int = 20, annual_periods: int = 252) -> None:
        super().__init__(period=period)
        if annual_periods <= 0:
            raise ValueError(f"annual_periods must be a positive integer, got {annual_periods}")
        self.annual_periods = annual_periods

    def calculate(
        self, data: Union[pd.Series, pd.DataFrame], price_col: str = "close"
    ) -> pd.Series:
        """
        Calculate annualized Historical Volatility series.

        Args:
            data: Input pandas Series or DataFrame.
            price_col: Column name if data is a DataFrame (default: 'close').

        Returns:
            Pandas Series containing annualized Historical Volatility values.
        """
        if isinstance(data, pd.DataFrame):
            if price_col not in data.columns:
                raise KeyError(f"Column '{price_col}' not found in DataFrame")
            series = data[price_col]
        elif isinstance(data, pd.Series):
            series = data
        else:
            raise TypeError(f"Expected pandas Series or DataFrame, got {type(data)}")

        log_returns = np.log(series / series.shift(1))
        rolling_std = log_returns.rolling(window=self.period, min_periods=self.period).std(ddof=1)

        annual_factor = np.sqrt(self.annual_periods)
        hv_series = rolling_std * annual_factor
        hv_series.name = f"HV_{self.period}"
        return hv_series


__all__ = ["HistoricalVolatility"]
