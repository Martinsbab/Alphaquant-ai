"""
AlphaQuant AI - Backtesting Order Manager

Manages backtest order lifecycles, order submission queues, and state transitions.
"""

from __future__ import annotations

from decimal import Decimal
from typing import Dict, List, Optional
import logging

from alphaquant.domain.entities.order import Order
from alphaquant.shared.kernel.types import OrderSide, OrderStatus, OrderType, TimeInForce

logger = logging.getLogger(__name__)


class BacktestOrderManager:
    """
    Order Manager handling active, pending, filled, and cancelled orders during backtest simulations.
    """

    def __init__(self) -> None:
        self.orders: Dict[str, Order] = {}

    def create_order(
        self,
        symbol: str,
        side: OrderSide,
        order_type: OrderType,
        quantity: Decimal,
        price: Optional[Decimal] = None,
        stop_price: Optional[Decimal] = None,
        time_in_force: TimeInForce = TimeInForce.GTC,
        strategy_id: Optional[str] = None,
        portfolio_id: str = "backtest_portfolio",
    ) -> Order:
        """
        Create and register a new order in PENDING status.

        Args:
            symbol: Ticker symbol.
            side: OrderSide (BUY / SELL).
            order_type: OrderType (MARKET, LIMIT, STOP).
            quantity: Order quantity.
            price: Limit price.
            stop_price: Stop price.
            time_in_force: Time in force.
            strategy_id: Strategy identifier.
            portfolio_id: Portfolio identifier.

        Returns:
            Created Order aggregate root entity.
        """
        order = Order(
            portfolio_id=portfolio_id,
            strategy_id=strategy_id,
            symbol=symbol.upper(),
            side=side,
            order_type=order_type,
            quantity=quantity,
            price=price,
            stop_price=stop_price,
            time_in_force=time_in_force,
            status=OrderStatus.PENDING,
        )
        self.orders[order.id] = order
        logger.debug(f"Created order {order.id}: {order.side.value} {order.quantity} {order.symbol}")
        return order

    def submit_order(self, order_id: str) -> Optional[Order]:
        """Transition order from PENDING to SUBMITTED."""
        order = self.orders.get(order_id)
        if order and order.status == OrderStatus.PENDING:
            order.submit()
            return order
        return None

    def cancel_order(self, order_id: str, reason: str = "User cancelled") -> Optional[Order]:
        """Cancel an active or pending order."""
        order = self.orders.get(order_id)
        if order and order.status in (OrderStatus.PENDING, OrderStatus.SUBMITTED, OrderStatus.PARTIALLY_FILLED):
            order.cancel(reason=reason)
            logger.debug(f"Cancelled order {order_id}: {reason}")
            return order
        return None

    def get_active_orders(self, symbol: Optional[str] = None) -> List[Order]:
        """Get all active (non-terminal) orders."""
        active_statuses = {OrderStatus.PENDING, OrderStatus.SUBMITTED, OrderStatus.PARTIALLY_FILLED}
        active_list = [o for o in self.orders.values() if o.status in active_statuses]

        if symbol:
            sym_upper = symbol.upper()
            return [o for o in active_list if o.symbol == sym_upper]
        return active_list

    def get_submitted_orders(self, symbol: Optional[str] = None) -> List[Order]:
        """Get all submitted orders."""
        submitted_list = [o for o in self.orders.values() if o.status == OrderStatus.SUBMITTED]
        if symbol:
            return [o for o in submitted_list if o.symbol == symbol.upper()]
        return submitted_list

    def get_order(self, order_id: str) -> Optional[Order]:
        """Get order by ID."""
        return self.orders.get(order_id)


__all__ = ["BacktestOrderManager"]
