"""
AlphaQuant AI - Trade Domain Entity

Represents an executed trade (order fill) in the system.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from typing import Optional

from alphaquant.shared.kernel.types import (
    Currency,
    Money,
    OrderId,
    OrderSide,
    PortfolioId,
    Symbol,
    Timestamp,
    TradeId,
    now_utc,
)
from alphaquant.shared.kernel.utils import generate_id


@dataclass
class Trade:
    """
    Trade domain entity representing an execution event.

    Records order fills, price, quantity, commission fees, and realized PnL.
    """

    order_id: OrderId
    portfolio_id: PortfolioId
    symbol: Symbol
    side: OrderSide
    quantity: Decimal
    price: Decimal
    commission: Money = field(default_factory=lambda: Money(amount=Decimal("0"), currency=Currency("USD")))
    realized_pnl: Optional[Money] = None
    executed_at: Timestamp = field(default_factory=lambda: Timestamp(now_utc()))
    id: TradeId = field(default_factory=lambda: TradeId(generate_id()))

    @property
    def gross_value(self) -> Money:
        """Calculate total gross monetary value of the trade execution."""
        return Money(amount=self.quantity * self.price, currency=self.commission.currency)

    @property
    def net_value(self) -> Money:
        """
        Calculate net monetary value considering commission fees.

        For BUY trades: gross_value + commission.
        For SELL trades: gross_value - commission.
        """
        if self.side == OrderSide.BUY:
            return self.gross_value + self.commission
        return self.gross_value - self.commission

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Trade):
            return NotImplemented
        return self.id == other.id

    def __hash__(self) -> int:
        return hash(self.id)
