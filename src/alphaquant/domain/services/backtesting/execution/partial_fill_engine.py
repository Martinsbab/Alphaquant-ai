"""
AlphaQuant AI - Backtesting Partial Fill Engine Module

Provides partial fill quantity computation and remaining order balance management.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Tuple


class PartialFillEngine:
    """
    Partial Fill Engine managing order execution quantities across multiple market bars.
    """

    def process_partial_fill(
        self,
        remaining_quantity: float,
        available_liquidity: float,
        is_fok: bool = False,
    ) -> Tuple[float, float, str]:
        """
        Calculate partial fill quantity and updated remaining balance.

        Args:
            remaining_quantity: Unfilled order balance quantity.
            available_liquidity: Maximum bar fill capacity.
            is_fok: True for Fill-Or-Kill order rules.

        Returns:
            Tuple of (fill_quantity, new_remaining_quantity, fill_status).
        """
        if available_liquidity <= 0:
            return 0.0, remaining_quantity, "UNFILLED"

        if available_liquidity >= remaining_quantity:
            return remaining_quantity, 0.0, "FILLED"

        if is_fok:
            # Fill-Or-Kill rejects order if full quantity cannot be filled immediately
            return 0.0, remaining_quantity, "REJECTED_FOK"

        # Partial fill
        fill_qty = available_liquidity
        new_rem = remaining_quantity - fill_qty
        return fill_qty, new_rem, "PARTIALLY_FILLED"


__all__ = ["PartialFillEngine"]
