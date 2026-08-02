"""
AlphaQuant AI - Base Indicator Interface

Abstract base class defining standard indicator initialization and calculate methods.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Union
import pandas as pd


class BaseIndicator(ABC):
    """
    Abstract base class for all technical indicators.
    """

    def __init__(self, period: int) -> None:
        if period <= 0:
            raise ValueError(f"Indicator period must be a positive integer, got {period}")
        self.period = period

    @abstractmethod
    def calculate(self, data: Union[pd.Series, pd.DataFrame], **kwargs) -> Union[pd.Series, pd.DataFrame]:
        """
        Calculate technical indicator over input time series data.

        Args:
            data: Pandas Series or DataFrame containing price/volume data.
            **kwargs: Additional parameters (e.g. column names).

        Returns:
            Pandas Series or DataFrame with calculated indicator values.
        """
        pass
