"""
AlphaQuant AI - Portfolio Manager (Trading Engine)

Manages real-time live portfolio position tracking, mark-to-market updates, and allocation limits.
"""

from __future__ import annotations

from decimal import Decimal
from typing import Dict, Optional
import logging

from alphaquant.domain.entities.position import Position

logger = logging.getLogger(__name__)


class LivePortfolioManager:
    """
    Portfolio Manager handling real-time position state tracking.
    """

    def __init__(self, initial_cash: Decimal = Decimal("100000.00")) -> None:
        self.cash_balance = initial_cash
        self.positions: Dict[str, Position] = {}

    def get_position(self, symbol: str) -> Optional[Position]:
        """Get active position for symbol."""
        return self.positions.get(symbol.upper())

    def update_mark_price(self, symbol: str, price: Decimal) -> None:
        """Update mark-to-market price for an active position."""
        sym = symbol.upper()
        if sym in self.positions:
            self.positions[sym].update_price(price)

    def calculate_total_equity(self) -> Decimal:
        """Calculate current total portfolio equity value."""
        pos_val = sum((p.quantity * p.current_price) for p in self.positions.values())
        return self.cash_balance + pos_val

    def get_all_positions(self) -> Dict[str, Position]:
        """Get copy of all active position holdings."""
        return dict(self.positions)


__all__ = ["LivePortfolioManager"]
