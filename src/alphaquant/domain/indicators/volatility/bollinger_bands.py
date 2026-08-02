"""
AlphaQuant AI - Bollinger Bands Indicator

Calculates upper, middle, lower volatility bands and normalized bandwidth.

Formulas:
    Middle_Band = SMA(Price, N)
    Std_Dev = StdDev(Price, N)
    Upper_Band = Middle_Band + k * Std_Dev
    Lower_Band = Middle_Band - k * Std_Dev
    Bandwidth = (Upper_Band - Lower_Band) / Middle_Band
"""

from __future__ import annotations

from typing import Union
import pandas as pd

from alphaquant.domain.indicators.trend.base import BaseIndicator


class BollingerBands(BaseIndicator):
    r"""
    Bollinger Bands technical indicator.

    Mathematical Formulas:
        \text{Middle} = \text{SMA}(P, N)
        \text{Upper} = \text{Middle} + k \cdot \sigma_N(P)
        \text{Lower} = \text{Middle} - k \cdot \sigma_N(P)
        \text{Bandwidth} = \frac{\text{Upper} - \text{Lower}}{\text{Middle}}

    Attributes:
        period: Moving average and standard deviation window N (default: 20).
        num_std: Number of standard deviations k (default: 2.0).
    """

    def __init__(self, period: int = 20, num_std: float = 2.0) -> None:
        super().__init__(period=period)
        if num_std <= 0:
            raise ValueError(f"num_std must be positive, got {num_std}")
        self.num_std = num_std

    def calculate(
        self, data: Union[pd.Series, pd.DataFrame], price_col: str = "close"
    ) -> pd.DataFrame:
        """
        Calculate Bollinger Bands components.

        Args:
            data: Input pandas Series or DataFrame.
            price_col: Column name if data is a DataFrame (default: 'close').

        Returns:
            Pandas DataFrame containing 'BB_UPPER', 'BB_MIDDLE', 'BB_LOWER', 'BB_BANDWIDTH'.
        """
        if isinstance(data, pd.DataFrame):
            if price_col not in data.columns:
                raise KeyError(f"Column '{price_col}' not found in DataFrame")
            series = data[price_col]
        elif isinstance(data, pd.Series):
            series = data
        else:
            raise TypeError(f"Expected pandas Series or DataFrame, got {type(data)}")

        middle_band = series.rolling(window=self.period, min_periods=self.period).mean()
        std_dev = series.rolling(window=self.period, min_periods=self.period).std(ddof=0)

        upper_band = middle_band + (self.num_std * std_dev)
        lower_band = middle_band - (self.num_std * std_dev)
        bandwidth = (upper_band - lower_band) / middle_band

        suffix = f"_{self.period}_{self.num_std}"
        res_df = pd.DataFrame(
            {
                f"BB_UPPER{suffix}": upper_band,
                f"BB_MIDDLE{suffix}": middle_band,
                f"BB_LOWER{suffix}": lower_band,
                f"BB_BANDWIDTH{suffix}": bandwidth,
            },
            index=series.index,
        )

        return res_df


__all__ = ["BollingerBands"]
