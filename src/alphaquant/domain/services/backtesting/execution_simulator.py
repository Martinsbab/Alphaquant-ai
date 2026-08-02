"""
AlphaQuant AI - Execution Simulator

Simulates order execution with realistic slippage models, commission structures,
and price matching against market bar data.
"""

from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
from typing import Dict, List, Optional, Tuple
import logging

from alphaquant.domain.entities.order import Order
from alphaquant.domain.entities.trade import Trade
from alphaquant.shared.kernel.types import OrderSide, OrderStatus, OrderType

logger = logging.getLogger(__name__)


class ExecutionSimulator:
    """
    Simulates realistic broker market order execution fills.

    Attributes:
        slippage_pct: Fixed slippage percentage (e.g. 0.0005 = 5 bps).
        commission_rate: Percentage commission rate (e.g. 0.0005 = 5 bps).
        min_commission: Minimum fee per executed trade.
    """

    def __init__(
        self,
        slippage_pct: Decimal = Decimal("0.0005"),
        commission_rate: Decimal = Decimal("0.0005"),
        min_commission: Decimal = Decimal("1.00"),
    ) -> None:
        self.slippage_pct = slippage_pct
        self.commission_rate = commission_rate
        self.min_commission = min_commission

    def calculate_fill_price(self, base_price: Decimal, side: OrderSide) -> Decimal:
        """
        Calculate fill price including slippage.

        For BUY: fill_price = base_price * (1 + slippage_pct)
        For SELL: fill_price = base_price * (1 - slippage_pct)
        """
        if side == OrderSide.BUY:
            return base_price * (Decimal("1") + self.slippage_pct)
        else:
            return base_price * (Decimal("1") - self.slippage_pct)

    def calculate_commission(self, trade_value: Decimal) -> Decimal:
        """Calculate commission fee based on percentage rate and minimum fee."""
        fee = trade_value * self.commission_rate
        return max(fee, self.min_commission)

    def execute_order(
        self,
        order: Order,
        current_bar: Dict[str, Decimal],
        timestamp: Optional[datetime] = None,
    ) -> Optional[Tuple[Decimal, Decimal, Decimal]]:
        """
        Execute an order against current bar data if price conditions are met.

        Args:
            order: Active Order entity.
            current_bar: Dict containing 'open', 'high', 'low', 'close', 'volume'.
            timestamp: Execution timestamp.

        Returns:
            Optional tuple: (fill_price, fill_quantity, commission_paid).
        """
        if order.status not in (OrderStatus.PENDING, OrderStatus.SUBMITTED, OrderStatus.PARTIALLY_FILLED):
            return None

        open_p = current_bar.get("open", current_bar.get("close", Decimal("100.00")))
        high_p = current_bar.get("high", open_p)
        low_p = current_bar.get("low", open_p)

        is_filled = False
        base_fill_price = open_p

        # 1. Market Orders execute at Open price
        if order.order_type == OrderType.MARKET:
            is_filled = True
            base_fill_price = open_p

        # 2. Limit Orders execute if limit price was reached
        elif order.order_type == OrderType.LIMIT:
            limit_p = order.price or open_p
            if order.side == OrderSide.BUY and low_p <= limit_p:
                is_filled = True
                base_fill_price = min(open_p, limit_p)
            elif order.side == OrderSide.SELL and high_p >= limit_p:
                is_filled = True
                base_fill_price = max(open_p, limit_p)

        # 3. Stop Orders execute if stop price was triggered
        elif order.order_type == OrderType.STOP:
            stop_p = order.stop_price or open_p
            if order.side == OrderSide.BUY and high_p >= stop_p:
                is_filled = True
                base_fill_price = max(open_p, stop_p)
            elif order.side == OrderSide.SELL and low_p <= stop_p:
                is_filled = True
                base_fill_price = min(open_p, stop_p)

        if not is_filled:
            return None

        fill_qty = order.quantity - order.filled_quantity
        fill_price = self.calculate_fill_price(base_fill_price, order.side)
        trade_value = fill_qty * fill_price
        commission = self.calculate_commission(trade_value)

        order.apply_fill(fill_quantity=fill_qty, fill_price=fill_price, commission=commission)
        return fill_price, fill_qty, commission


__all__ = ["ExecutionSimulator"]
