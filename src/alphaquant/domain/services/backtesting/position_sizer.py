"""
AlphaQuant AI - Position Sizer Module

Calculates position sizing quantities based on capital allocation models:
Fixed Dollar, Fixed Percentage, Volatility-Adjusted (ATR), and Kelly Criterion.
"""

from __future__ import annotations

from enum import Enum
from decimal import Decimal
from typing import Optional
import logging

from alphaquant.shared.utils import round_quantity

logger = logging.getLogger(__name__)


class SizingModel(str, Enum):
    """Supported position sizing models."""
    FIXED_DOLLAR = "FIXED_DOLLAR"
    FIXED_PERCENT = "FIXED_PERCENT"
    VOLATILITY_ATR = "VOLATILITY_ATR"
    KELLY = "KELLY"


class PositionSizer:
    """
    Position Sizing engine for trade allocation.

    Attributes:
        model: SizingModel enum.
        fixed_dollar: Dollar allocation per trade for FIXED_DOLLAR model.
        pct_allocation: Portfolio percentage allocation for FIXED_PERCENT model (0.01 = 1%).
        risk_pct: Capital at risk percentage for VOLATILITY_ATR model (0.01 = 1%).
        atr_multiplier: ATR stop distance multiplier for VOLATILITY_ATR model.
    """

    def __init__(
        self,
        model: SizingModel = SizingModel.FIXED_PERCENT,
        fixed_dollar: Decimal = Decimal("10000.00"),
        pct_allocation: Decimal = Decimal("0.10"),
        risk_pct: Decimal = Decimal("0.01"),
        atr_multiplier: Decimal = Decimal("2.0"),
    ) -> None:
        self.model = model
        self.fixed_dollar = fixed_dollar
        self.pct_allocation = pct_allocation
        self.risk_pct = risk_pct
        self.atr_multiplier = atr_multiplier

    def calculate_quantity(
        self,
        price: Decimal,
        equity: Decimal,
        atr: Optional[Decimal] = None,
        win_rate: Optional[Decimal] = None,
        win_loss_ratio: Optional[Decimal] = None,
    ) -> Decimal:
        """
        Calculate order quantity based on configured sizing model.

        Args:
            price: Asset entry price.
            equity: Total portfolio equity.
            atr: Average True Range (required for VOLATILITY_ATR).
            win_rate: Win rate decimal for Kelly criterion.
            win_loss_ratio: Average win to average loss ratio for Kelly criterion.

        Returns:
            Calculated position quantity Decimal.
        """
        if price <= Decimal("0"):
            raise ValueError(f"Price must be positive, got {price}")
        if equity <= Decimal("0"):
            return Decimal("0")

        if self.model == SizingModel.FIXED_DOLLAR:
            target_cash = min(self.fixed_dollar, equity)
            qty = target_cash / price

        elif self.model == SizingModel.FIXED_PERCENT:
            target_cash = equity * self.pct_allocation
            qty = target_cash / price

        elif self.model == SizingModel.VOLATILITY_ATR:
            if atr is None or atr <= Decimal("0"):
                logger.warning("ATR value invalid for VOLATILITY_ATR sizing; defaulting to FIXED_PERCENT")
                target_cash = equity * self.pct_allocation
                qty = target_cash / price
            else:
                risk_amount = equity * self.risk_pct
                stop_distance = atr * self.atr_multiplier
                qty = risk_amount / stop_distance

        elif self.model == SizingModel.KELLY:
            w = win_rate if win_rate is not None else Decimal("0.5")
            r = win_loss_ratio if win_loss_ratio is not None else Decimal("1.5")
            # Kelly fraction: f* = (w * r - (1 - w)) / r
            kelly_f = (w * r - (Decimal("1") - w)) / r
            kelly_f = max(Decimal("0"), min(kelly_f, Decimal("0.25")))  # Half/Quarter Kelly cap
            target_cash = equity * kelly_f
            qty = target_cash / price

        else:
            qty = (equity * Decimal("0.05")) / price

        return round_quantity(qty)


__all__ = [
    "SizingModel",
    "PositionSizer",
]
