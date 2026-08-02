"""
AlphaQuant AI - Donchian Channels Indicator

Calculates price channel bounds based on rolling N-period High and Low extremes.

Formulas:
    Upper_Channel_t = Max(High, N)
    Lower_Channel_t = Min(Low, N)
    Middle_Channel_t = (Upper_Channel_t + Lower_Channel_t) / 2
"""

from __future__ import annotations

import pandas as pd

from alphaquant.domain.indicators.trend.base import BaseIndicator


class DonchianChannels(BaseIndicator):
    r"""
    Donchian Channels technical indicator.

    Mathematical Formulas:
        \text{Upper}_t = \max_{N}(H)
        \text{Lower}_t = \min_{N}(L)
        \text{Middle}_t = \frac{\text{Upper}_t + \text{Lower}_t}{2}

    Attributes:
        period: Lookback window N (default: 20).
    """

    def __init__(self, period: int = 20) -> None:
        super().__init__(period=period)

    def calculate(
        self,
        data: pd.DataFrame,
        high_col: str = "high",
        low_col: str = "low",
    ) -> pd.DataFrame:
        """
        Calculate Donchian Channels components.

        Args:
            data: Input pandas DataFrame with high and low columns.
            high_col: High price column name (default: 'high').
            low_col: Low price column name (default: 'low').

        Returns:
            Pandas DataFrame containing 'DONCHIAN_UPPER', 'DONCHIAN_MIDDLE', 'DONCHIAN_LOWER'.
        """
        if not isinstance(data, pd.DataFrame):
            raise TypeError(f"DonchianChannels requires a pandas DataFrame, got {type(data)}")

        for col in [high_col, low_col]:
            if col not in data.columns:
                raise KeyError(f"Required column '{col}' not found in DataFrame")

        high = data[high_col]
        low = data[low_col]

        upper_channel = high.rolling(window=self.period, min_periods=self.period).max()
        lower_channel = low.rolling(window=self.period, min_periods=self.period).min()
        middle_channel = (upper_channel + lower_channel) / 2.0

        suffix = f"_{self.period}"
        res_df = pd.DataFrame(
            {
                f"DONCHIAN_UPPER{suffix}": upper_channel,
                f"DONCHIAN_MIDDLE{suffix}": middle_channel,
                f"DONCHIAN_LOWER{suffix}": lower_channel,
            },
            index=data.index,
        )

        return res_df


__all__ = ["DonchianChannels"]
