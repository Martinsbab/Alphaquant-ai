"""
AlphaQuant AI - Trade Validator (Trading Engine)

Validates signals and pre-trade order parameters prior to submission.
"""

from __future__ import annotations

from decimal import Decimal
from typing import Optional, Tuple
import logging

from alphaquant.domain.entities.order import Order
from alphaquant.domain.entities.signal import Signal
from alphaquant.shared.kernel.types import SignalType

logger = logging.getLogger(__name__)


class TradeValidator:
    """
    Validator service enforcing pre-trade checks and order parameter validity.
    """

    def validate_signal(self, signal: Signal) -> Tuple[bool, str]:
        """
        Validate incoming Signal entity.

        Args:
            signal: Signal domain entity.

        Returns:
            Tuple of (is_valid: bool, reason: str).
        """
        if signal.signal_type == SignalType.HOLD:
            return False, "Signal is HOLD, no trade execution required"

        if signal.strength <= Decimal("0"):
            return False, f"Signal strength must be positive, got {signal.strength}"

        if not signal.symbol:
            return False, "Signal missing symbol"

        return True, "Valid"

    def validate_order_parameters(
        self,
        symbol: str,
        quantity: Decimal,
        price: Optional[Decimal] = None,
        min_quantity: Decimal = Decimal("0.0001"),
    ) -> Tuple[bool, str]:
        """
        Validate proposed order parameters.

        Args:
            symbol: Ticker symbol.
            quantity: Proposed quantity.
            price: Order price.
            min_quantity: Minimum allowed order quantity.

        Returns:
            Tuple of (is_valid: bool, reason: str).
        """
        if not symbol or len(symbol) == 0:
            return False, "Invalid symbol"

        if quantity < min_quantity:
            return False, f"Order quantity ({quantity}) below minimum allowed ({min_quantity})"

        if price is not None and price <= Decimal("0"):
            return False, f"Order price must be positive, got {price}"

        return True, "Valid"


__all__ = ["TradeValidator"]
