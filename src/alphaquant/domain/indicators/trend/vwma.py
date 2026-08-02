"""
AlphaQuant AI - Volume Weighted Moving Average (VWMA) Indicator

Calculates moving average weighted by trading volume over a rolling window.

Formula:
    VWMA_t = sum_{i=0}^{N-1} (Price_{t-i} * Volume_{t-i}) / sum_{i=0}^{N-1} Volume_{t-i}
"""

from __future__ import annotations

import pandas as pd

from alphaquant.domain.indicators.trend.base import BaseIndicator


class VWMA(BaseIndicator):
    r"""
    Volume Weighted Moving Average (VWMA) technical indicator.

    Mathematical Formula:
        VWMA_t = \sum_{i=0}^{N-1} (Price_{t-i} * Volume_{t-i}) / \sum_{i=0}^{N-1} Volume_{t-i}

    Attributes:
        period: Rolling window length N (default: 20).
    """

    def __init__(self, period: int = 20) -> None:
        super().__init__(period=period)

    def calculate(
        self,
        data: pd.DataFrame,
        price_col: str = "close",
        volume_col: str = "volume",
    ) -> pd.Series:
        """
        Calculate Volume Weighted Moving Average (VWMA) over input DataFrame.

        Args:
            data: Input pandas DataFrame containing price_col and volume_col.
            price_col: Price column name (default: 'close').
            volume_col: Volume column name (default: 'volume').

        Returns:
            Pandas Series containing calculated VWMA values.

        Raises:
            KeyError: If required price or volume column is missing.
            TypeError: If input data is not a pandas DataFrame.
        """
        if not isinstance(data, pd.DataFrame):
            raise TypeError(f"VWMA requires a pandas DataFrame, got {type(data)}")

        if price_col not in data.columns:
            raise KeyError(f"Price column '{price_col}' not found in DataFrame")
        if volume_col not in data.columns:
            raise KeyError(f"Volume column '{volume_col}' not found in DataFrame")

        price = data[price_col]
        volume = data[volume_col]

        pv = price * volume
        pv_sum = pv.rolling(window=self.period, min_periods=self.period).sum()
        v_sum = volume.rolling(window=self.period, min_periods=self.period).sum()

        vwma_series = pv_sum / v_sum
        vwma_series.name = f"VWMA_{self.period}"
        return vwma_series


__all__ = ["VWMA"]
