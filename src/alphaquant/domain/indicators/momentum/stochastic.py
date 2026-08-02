"""
AlphaQuant AI - Stochastic Oscillator Indicator

Calculates Stochastic Oscillator %K and %D lines comparing close price to price range over N periods.

Formulas:
    Fast_%K = 100 * (Close_t - Min(Low, k_period)) / (Max(High, k_period) - Min(Low, k_period))
    %K = SMA(Fast_%K, k_smooth)
    %D = SMA(%K, d_period)
"""

from __future__ import annotations

import pandas as pd

from alphaquant.domain.indicators.trend.base import BaseIndicator


class Stochastic(BaseIndicator):
    r"""
    Stochastic Oscillator technical indicator.

    Mathematical Formulas:
        \%K_t = 100 \cdot \frac{C_t - \min_{N}(L)}{\max_{N}(H) - \min_{N}(L)}
        \%D_t = \text{SMA}(\%K, \text{d\_period})

    Attributes:
        k_period: Lookback period for High/Low range N (default: 14).
        d_period: Moving average period for %D signal line (default: 3).
        k_smooth: Smoothing period for %K line (default: 3).
    """

    def __init__(self, k_period: int = 14, d_period: int = 3, k_smooth: int = 3) -> None:
        super().__init__(period=k_period)
        self.k_period = k_period
        self.d_period = d_period
        self.k_smooth = k_smooth

    def calculate(
        self,
        data: pd.DataFrame,
        high_col: str = "high",
        low_col: str = "low",
        close_col: str = "close",
    ) -> pd.DataFrame:
        """
        Calculate Stochastic %K and %D lines.

        Args:
            data: Input pandas DataFrame with high, low, close columns.
            high_col: High price column name (default: 'high').
            low_col: Low price column name (default: 'low').
            close_col: Close price column name (default: 'close').

        Returns:
            Pandas DataFrame containing 'STOCH_K' and 'STOCH_D'.
        """
        if not isinstance(data, pd.DataFrame):
            raise TypeError(f"Stochastic requires a pandas DataFrame, got {type(data)}")

        for col in [high_col, low_col, close_col]:
            if col not in data.columns:
                raise KeyError(f"Required column '{col}' not found in DataFrame")

        high = data[high_col]
        low = data[low_col]
        close = data[close_col]

        lowest_low = low.rolling(window=self.k_period, min_periods=self.k_period).min()
        highest_high = high.rolling(window=self.k_period, min_periods=self.k_period).max()

        price_range = highest_high - lowest_low
        fast_k = 100.0 * ((close - lowest_low) / price_range)

        # Smooth %K and calculate %D
        k_line = fast_k.rolling(window=self.k_smooth, min_periods=self.k_smooth).mean()
        d_line = k_line.rolling(window=self.d_period, min_periods=self.d_period).mean()

        suffix = f"_{self.k_period}_{self.d_period}_{self.k_smooth}"
        res_df = pd.DataFrame(
            {
                f"STOCH_K{suffix}": k_line,
                f"STOCH_D{suffix}": d_line,
            },
            index=data.index,
        )

        return res_df


__all__ = ["Stochastic"]
