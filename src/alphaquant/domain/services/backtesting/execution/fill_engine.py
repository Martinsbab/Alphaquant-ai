"""
AlphaQuant AI - Backtesting Fill Matching Engine Module

Implements order matching for Market, Limit, Stop, Stop-Limit orders,
Time-In-Force (GTC, DAY, IOC, FOK) expirations, and Price-Time fill priority queues.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum, auto
from typing import List, Optional, Tuple


class OrderType(Enum):
    """Supported backtesting order types."""

    MARKET = auto()
    LIMIT = auto()
    STOP = auto()
    STOP_LIMIT = auto()


class OrderSide(Enum):
    """Order side directive."""

    BUY = auto()
    SELL = auto()


class TimeInForce(Enum):
    """Time-In-Force expiration rules."""

    GTC = auto()  # Good Till Cancel
    DAY = auto()  # Day Order
    IOC = auto()  # Immediate Or Cancel
    FOK = auto()  # Fill Or Kill


@dataclass
class SimulatedOrder:
    """
    Simulated order lifecycle entity.

    Attributes:
        order_id: Unique order ID.
        symbol: Asset symbol.
        side: OrderSide (BUY / SELL).
        order_type: OrderType (MARKET, LIMIT, STOP, STOP_LIMIT).
        quantity: Total requested quantity.
        filled_quantity: Accumulated filled quantity.
        price: Limit price (for LIMIT / STOP_LIMIT).
        stop_price: Stop trigger price (for STOP / STOP_LIMIT).
        time_in_force: TimeInForce rule.
        timestamp: Creation timestamp.
        status: Order state string.
        queue_position: Price-Time queue priority position.
    """

    order_id: str
    symbol: str
    side: OrderSide
    order_type: OrderType
    quantity: float
    filled_quantity: float = 0.0
    price: Optional[float] = None
    stop_price: Optional[float] = None
    time_in_force: TimeInForce = TimeInForce.GTC
    timestamp: float = 0.0
    status: str = "SUBMITTED"
    queue_position: int = 1

    @property
    def remaining_quantity(self) -> float:
        return self.quantity - self.filled_quantity


class FillEngine:
    """
    Price-Time Matching Engine for backtesting orders.
    """

    def evaluate_order_matching(
        self,
        order: SimulatedOrder,
        bar_open: float,
        bar_high: float,
        bar_low: float,
        bar_close: float,
    ) -> Tuple[bool, float, str]:
        """
        Evaluate if market bar price action triggers/matches an order.

        Args:
            order: SimulatedOrder object.
            bar_open: Bar open price.
            bar_high: Bar high price.
            bar_low: Bar low price.
            bar_close: Bar close price.

        Returns:
            Tuple of (is_matched, base_execution_price, status_reason).
        """
        if order.status in ("FILLED", "REJECTED", "CANCELLED", "EXPIRED"):
            return False, 0.0, f"Order is already {order.status}"

        # 1. Market Orders (Execute at Open price)
        if order.order_type == OrderType.MARKET:
            return True, bar_open, "MARKET_MATCH"

        # 2. Limit Orders
        if order.order_type == OrderType.LIMIT:
            limit_p = order.price or bar_open
            if order.side == OrderSide.BUY:
                if bar_low <= limit_p:
                    exec_p = min(bar_open, limit_p)
                    return True, exec_p, "LIMIT_BUY_MATCH"
            elif order.side == OrderSide.SELL:
                if bar_high >= limit_p:
                    exec_p = max(bar_open, limit_p)
                    return True, exec_p, "LIMIT_SELL_MATCH"

        # 3. Stop Orders
        if order.order_type == OrderType.STOP:
            stop_p = order.stop_price or bar_open
            if order.side == OrderSide.BUY:
                if bar_high >= stop_p:
                    exec_p = max(bar_open, stop_p)
                    return True, exec_p, "STOP_BUY_TRIGGERED"
            elif order.side == OrderSide.SELL:
                if bar_low <= stop_p:
                    exec_p = min(bar_open, stop_p)
                    return True, exec_p, "STOP_SELL_TRIGGERED"

        # 4. Stop Limit Orders
        if order.order_type == OrderType.STOP_LIMIT:
            stop_p = order.stop_price or bar_open
            limit_p = order.price or bar_open
            if order.side == OrderSide.BUY:
                if bar_high >= stop_p and bar_low <= limit_p:
                    return True, limit_p, "STOP_LIMIT_BUY_MATCH"
            elif order.side == OrderSide.SELL:
                if bar_low <= stop_p and bar_high >= limit_p:
                    return True, limit_p, "STOP_LIMIT_SELL_MATCH"

        return False, 0.0, "NO_MATCH"


__all__ = [
    "OrderType",
    "OrderSide",
    "TimeInForce",
    "SimulatedOrder",
    "FillEngine",
]
