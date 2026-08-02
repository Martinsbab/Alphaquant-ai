"""
AlphaQuant AI - Keltner Channels Indicator

Calculates volatility channel envelopes based on EMA and Average True Range (ATR).

Formulas:
    Middle_Channel = EMA(Close, N)
    ATR_val = ATR(High, Low, Close, N)
    Upper_Channel = Middle_Channel + k * ATR_val
    Lower_Channel = Middle_Channel - k * ATR_val
"""

from __future__ import annotations

import pandas as pd

from alphaquant.domain.indicators.trend.base import BaseIndicator
from alphaquant.domain.indicators.volatility.atr import ATR


class KeltnerChannels(BaseIndicator):
    r"""
    Keltner Channels technical indicator.

    Mathematical Formulas:
        \text{Middle} = \text{EMA}(C, N)
        \text{Upper} = \text{Middle} + k \cdot \text{ATR}(N)
        \text{Lower} = \text{Middle} - k \cdot \text{ATR}(N)

    Attributes:
        period: EMA and ATR smoothing period N (default: 20).
        atr_multiplier: Multiplier factor k (default: 2.0).
    """

    def __init__(self, period: int = 20, atr_multiplier: float = 2.0) -> None:
        super().__init__(period=period)
        if atr_multiplier <= 0:
            raise ValueError(f"atr_multiplier must be positive, got {atr_multiplier}")
        self.atr_multiplier = atr_multiplier

    def calculate(
        self,
        data: pd.DataFrame,
        high_col: str = "high",
        low_col: str = "low",
        close_col: str = "close",
    ) -> pd.DataFrame:
        """
        Calculate Keltner Channels components.

        Args:
            data: Input pandas DataFrame with high, low, close columns.
            high_col: High price column name (default: 'high').
            low_col: Low price column name (default: 'low').
            close_col: Close price column name (default: 'close').

        Returns:
            Pandas DataFrame containing 'KELTNER_UPPER', 'KELTNER_MIDDLE', 'KELTNER_LOWER'.
        """
        if not isinstance(data, pd.DataFrame):
            raise TypeError(f"KeltnerChannels requires a pandas DataFrame, got {type(data)}")

        for col in [high_col, low_col, close_col]:
            if col not in data.columns:
                raise KeyError(f"Required column '{col}' not found in DataFrame")

        close = data[close_col]
        middle_channel = close.ewm(span=self.period, adjust=False, min_periods=self.period).mean()

        atr_indicator = ATR(period=self.period)
        atr_series = atr_indicator.calculate(data, high_col=high_col, low_col=low_col, close_col=close_col)

        upper_channel = middle_channel + (self.atr_multiplier * atr_series)
        lower_channel = middle_channel - (self.atr_multiplier * atr_series)

        suffix = f"_{self.period}_{self.atr_multiplier}"
        res_df = pd.DataFrame(
            {
                f"KELTNER_UPPER{suffix}": upper_channel,
                f"KELTNER_MIDDLE{suffix}": middle_channel,
                f"KELTNER_LOWER{suffix}": lower_channel,
            },
            index=data.index,
        )

        return res_df


__all__ = ["KeltnerChannels"]
