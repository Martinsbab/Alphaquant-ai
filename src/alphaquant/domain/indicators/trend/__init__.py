"""
AlphaQuant AI - Trend Indicators Package

Trend indicators: SMA, EMA, VWMA, ADX.
"""

from alphaquant.domain.indicators.trend.adx import ADX
from alphaquant.domain.indicators.trend.base import BaseIndicator
from alphaquant.domain.indicators.trend.ema import EMA
from alphaquant.domain.indicators.trend.sma import SMA
from alphaquant.domain.indicators.trend.vwma import VWMA

__all__ = [
    "BaseIndicator",
    "SMA",
    "EMA",
    "VWMA",
    "ADX",
]
