"""
AlphaQuant AI - Relative Strength Index (RSI) Indicator

Calculates momentum velocity and magnitude of directional price movements.

Formula:
    Delta = Price_t - Price_{t-1}
    Gain = max(Delta, 0), Loss = max(-Delta, 0)
    Smoothed_Gain = Wilder_Smooth(Gain, N)
    Smoothed_Loss = Wilder_Smooth(Loss, N)
    RS = Smoothed_Gain / Smoothed_Loss
    RSI = 100 - (100 / (1 + RS))
"""

from __future__ import annotations

from typing import Union
import pandas as pd

from alphaquant.domain.indicators.trend.base import BaseIndicator


class RSI(BaseIndicator):
    r"""
    Relative Strength Index (RSI) technical indicator.

    Mathematical Formula:
        \Delta P_t = P_t - P_{t-1}
        U_t = \max(\Delta P_t, 0), \quad D_t = \max(-\Delta P_t, 0)
        RS = \frac{\text{WilderSmooth}(U, N)}{\text{WilderSmooth}(D, N)}
        RSI = 100 - \frac{100}{1 + RS}

    Attributes:
        period: Smoothing period N (default: 14).
    """

    def __init__(self, period: int = 14) -> None:
        super().__init__(period=period)

    def calculate(
        self, data: Union[pd.Series, pd.DataFrame], price_col: str = "close"
    ) -> pd.Series:
        """
        Calculate RSI over input price series or DataFrame.

        Args:
            data: Input pandas Series or DataFrame containing price_col.
            price_col: Column name if data is a DataFrame (default: 'close').

        Returns:
            Pandas Series containing RSI values bounded between 0 and 100.
        """
        if isinstance(data, pd.DataFrame):
            if price_col not in data.columns:
                raise KeyError(f"Column '{price_col}' not found in DataFrame")
            series = data[price_col]
        elif isinstance(data, pd.Series):
            series = data
        else:
            raise TypeError(f"Expected pandas Series or DataFrame, got {type(data)}")

        delta = series.diff()
        gain = delta.clip(lower=0)
        loss = -delta.clip(upper=0)

        # Wilder's exponential smoothing
        alpha = 1.0 / self.period
        avg_gain = gain.ewm(alpha=alpha, adjust=False, min_periods=self.period).mean()
        avg_loss = loss.ewm(alpha=alpha, adjust=False, min_periods=self.period).mean()

        rs = avg_gain / avg_loss
        rsi = 100.0 - (100.0 / (1.0 + rs))

        # Handle 0 loss condition
        rsi = rsi.fillna(100.0)
        rsi.name = f"RSI_{self.period}"
        return rsi


__all__ = ["RSI"]
