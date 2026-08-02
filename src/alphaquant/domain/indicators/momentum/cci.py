"""
AlphaQuant AI - Commodity Channel Index (CCI) Indicator

Measures current price level relative to an average price level over N periods.

Formulas:
    TP_t = (High_t + Low_t + Close_t) / 3
    SMA_TP_t = SMA(TP, N)
    MAD_t = (1 / N) * sum_{i=0}^{N-1} |TP_{t-i} - SMA_TP_t|
    CCI_t = (TP_t - SMA_TP_t) / (0.015 * MAD_t)
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from alphaquant.domain.indicators.trend.base import BaseIndicator


class CCI(BaseIndicator):
    r"""
    Commodity Channel Index (CCI) technical indicator.

    Mathematical Formulas:
        TP_t = \frac{H_t + L_t + C_t}{3}
        \text{MAD}_t = \frac{1}{N} \sum_{i=0}^{N-1} |TP_{t-i} - \text{SMA}_t|
        \text{CCI}_t = \frac{TP_t - \text{SMA}_t}{0.015 \cdot \text{MAD}_t}

    Attributes:
        period: Lookback window length N (default: 20).
        constant: Scaling factor constant (default: 0.015).
    """

    def __init__(self, period: int = 20, constant: float = 0.015) -> None:
        super().__init__(period=period)
        self.constant = constant

    def calculate(
        self,
        data: pd.DataFrame,
        high_col: str = "high",
        low_col: str = "low",
        close_col: str = "close",
    ) -> pd.Series:
        """
        Calculate Commodity Channel Index (CCI).

        Args:
            data: Input pandas DataFrame with high, low, close columns.
            high_col: High price column (default: 'high').
            low_col: Low price column (default: 'low').
            close_col: Close price column (default: 'close').

        Returns:
            Pandas Series containing CCI values.
        """
        if not isinstance(data, pd.DataFrame):
            raise TypeError(f"CCI requires a pandas DataFrame, got {type(data)}")

        for col in [high_col, low_col, close_col]:
            if col not in data.columns:
                raise KeyError(f"Required column '{col}' not found in DataFrame")

        tp = (data[high_col] + data[low_col] + data[close_col]) / 3.0
        tp_sma = tp.rolling(window=self.period, min_periods=self.period).mean()

        # Calculate Mean Absolute Deviation (MAD)
        def calc_mad(window: np.ndarray) -> float:
            mean = window.mean()
            return float(np.abs(window - mean).mean())

        mad = tp.rolling(window=self.period, min_periods=self.period).apply(calc_mad, raw=True)

        cci_series = (tp - tp_sma) / (self.constant * mad)
        cci_series.name = f"CCI_{self.period}"
        return cci_series


__all__ = ["CCI"]
