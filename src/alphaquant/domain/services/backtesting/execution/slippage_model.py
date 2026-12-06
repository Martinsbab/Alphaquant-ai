"""
AlphaQuant AI - Backtesting Slippage Models Module

Provides abstract slippage model contracts and 5 dedicated slippage implementations:
1. FixedSlippageModel (Fixed absolute amount / pips)
2. PercentageSlippageModel (Percentage / basis points of price)
3. ATRBasedSlippageModel (Scaled by Average True Range)
4. VolatilityAdjustedSlippageModel (Scaled by dynamic market volatility)
5. LiquidityAwareSlippageModel (Square-root volume market impact)
"""

from __future__ import annotations

from abc import ABC, abstractmethod
import math
from typing import Optional


class AbstractSlippageModel(ABC):
    """Abstract Base Class for backtesting slippage models."""

    @abstractmethod
    def calculate_slippage(
        self,
        price: float,
        quantity: float,
        volume: float,
        is_buy: bool,
        atr: Optional[float] = None,
        volatility: Optional[float] = None,
    ) -> float:
        """
        Calculate price slippage per share/unit.

        Args:
            price: Base requested price.
            quantity: Executed trade quantity.
            volume: Current market bar total volume.
            is_buy: True for BUY orders, False for SELL orders.
            atr: Optional Average True Range (ATR) indicator value.
            volatility: Optional market volatility decimal (e.g. 0.20 = 20%).

        Returns:
            Slippage adjustment amount per share/unit (positive for BUY, negative for SELL).
        """
        pass


class FixedSlippageModel(AbstractSlippageModel):
    """
    Fixed absolute amount or pips slippage model.
    E.g., 2.3 pips = 0.00023 price shift.
    """

    def __init__(
        self,
        fixed_amount: float = 0.00023,
        pips: Optional[float] = None,
        pip_size: float = 0.0001,
        slippage_bps: Optional[float] = None,
    ) -> None:
        if pips is not None:
            self.fixed_amount = pips * pip_size
        elif slippage_bps is not None:
            # Fallback for bps initialization
            self.fixed_amount = slippage_bps * 0.0001
        else:
            self.fixed_amount = fixed_amount

    def calculate_slippage(
        self,
        price: float,
        quantity: float,
        volume: float,
        is_buy: bool,
        atr: Optional[float] = None,
        volatility: Optional[float] = None,
    ) -> float:
        slippage = self.fixed_amount
        return slippage if is_buy else -slippage


class PercentageSlippageModel(AbstractSlippageModel):
    """
    Percentage or basis-points of price slippage model.
    E.g. 0.05% = 0.0005 * price (5 bps).
    """

    def __init__(self, percentage: float = 0.0005) -> None:
        self.percentage = percentage

    def calculate_slippage(
        self,
        price: float,
        quantity: float,
        volume: float,
        is_buy: bool,
        atr: Optional[float] = None,
        volatility: Optional[float] = None,
    ) -> float:
        slippage = price * self.percentage
        return slippage if is_buy else -slippage


class ATRBasedSlippageModel(AbstractSlippageModel):
    """
    ATR-based slippage model: Slippage = atr * atr_multiplier.
    Adapts slippage directly to volatility regime.
    """

    def __init__(self, atr_multiplier: float = 0.10, default_atr: float = 0.0020) -> None:
        self.atr_multiplier = atr_multiplier
        self.default_atr = default_atr

    def calculate_slippage(
        self,
        price: float,
        quantity: float,
        volume: float,
        is_buy: bool,
        atr: Optional[float] = None,
        volatility: Optional[float] = None,
    ) -> float:
        effective_atr = atr if (atr is not None and atr > 0) else (price * 0.01 if price > 0 else self.default_atr)
        slippage = effective_atr * self.atr_multiplier
        return slippage if is_buy else -slippage


class VolatilityAdjustedSlippageModel(AbstractSlippageModel):
    """
    Volatility-adjusted slippage model: Slippage = price * base_pct * (volatility / target_vol).
    Expands during high volatility and shrinks during low volatility regimes.
    """

    def __init__(self, base_pct: float = 0.0005, target_vol: float = 0.15) -> None:
        self.base_pct = base_pct
        self.target_vol = max(0.0001, target_vol)

    def calculate_slippage(
        self,
        price: float,
        quantity: float,
        volume: float,
        is_buy: bool,
        atr: Optional[float] = None,
        volatility: Optional[float] = None,
    ) -> float:
        current_vol = volatility if (volatility is not None and volatility > 0) else self.target_vol
        vol_scaler = current_vol / self.target_vol
        slippage = price * self.base_pct * vol_scaler
        return slippage if is_buy else -slippage


class LiquidityAwareSlippageModel(AbstractSlippageModel):
    """
    Liquidity-aware non-linear market impact model:
    Slippage = gamma * price * sqrt(order_quantity / bar_volume).
    """

    def __init__(self, impact_gamma: float = 0.10) -> None:
        self.impact_gamma = impact_gamma

    def calculate_slippage(
        self,
        price: float,
        quantity: float,
        volume: float,
        is_buy: bool,
        atr: Optional[float] = None,
        volatility: Optional[float] = None,
    ) -> float:
        if volume <= 0:
            vol_ratio = 1.0
        else:
            vol_ratio = min(1.0, quantity / volume)

        impact = self.impact_gamma * price * math.sqrt(vol_ratio)
        return impact if is_buy else -impact


# Alias for backward compatibility
VolumeShareSlippageModel = LiquidityAwareSlippageModel


__all__ = [
    "AbstractSlippageModel",
    "FixedSlippageModel",
    "PercentageSlippageModel",
    "ATRBasedSlippageModel",
    "VolatilityAdjustedSlippageModel",
    "LiquidityAwareSlippageModel",
    "VolumeShareSlippageModel",
]
