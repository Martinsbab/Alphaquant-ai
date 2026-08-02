"""
AlphaQuant AI - Broker Interface (Trading Engine)

Abstract broker API protocol defining order placement, cancellations, position queries,
and account balance operations, along with a simulated paper broker implementation.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from decimal import Decimal
from typing import Dict, List, Optional
import logging

from alphaquant.domain.entities.order import Order
from alphaquant.domain.entities.position import Position
from alphaquant.shared.kernel.types import OrderSide, OrderStatus, OrderType

logger = logging.getLogger(__name__)


class AbstractBrokerInterface(ABC):
    """Abstract interface defining the standard contract for all broker adapters."""

    @abstractmethod
    async def connect(self) -> bool:
        """Establish connection to broker API."""
        pass

    @abstractmethod
    async def disconnect(self) -> None:
        """Disconnect from broker API."""
        pass

    @abstractmethod
    async def submit_order(self, order: Order) -> Order:
        """Submit order to broker."""
        pass

    @abstractmethod
    async def cancel_order(self, order_id: str) -> bool:
        """Cancel active order."""
        pass

    @abstractmethod
    async def get_positions(self) -> Dict[str, Position]:
        """Fetch current positions."""
        pass

    @abstractmethod
    async def get_account_balance(self) -> Decimal:
        """Fetch current total cash/equity balance."""
        pass


class SimulatedPaperBroker(AbstractBrokerInterface):
    """In-memory simulated broker implementation for paper trading."""

    def __init__(self, initial_balance: Decimal = Decimal("100000.00")) -> None:
        self.balance = initial_balance
        self.positions: Dict[str, Position] = {}
        self.orders: Dict[str, Order] = {}
        self.is_connected = False

    async def connect(self) -> bool:
        self.is_connected = True
        logger.info("SimulatedPaperBroker connected")
        return True

    async def disconnect(self) -> None:
        self.is_connected = False
        logger.info("SimulatedPaperBroker disconnected")

    async def submit_order(self, order: Order) -> Order:
        if not self.is_connected:
            raise ConnectionError("Broker is not connected")

        order.submit()
        self.orders[order.id] = order

        # Instant fill for MARKET paper orders
        if order.order_type == OrderType.MARKET:
            fill_p = order.price or Decimal("100.00")
            order.apply_fill(fill_quantity=order.quantity, fill_price=fill_p, commission=Decimal("1.00"))

            # Update position
            sym = order.symbol.upper()
            if order.side == OrderSide.BUY:
                self.balance -= order.quantity * fill_p
                if sym in self.positions:
                    self.positions[sym].increase(order.quantity, fill_p)
                else:
                    self.positions[sym] = Position(
                        portfolio_id=order.portfolio_id,
                        symbol=sym,
                        quantity=order.quantity,
                        average_entry_price=fill_p,
                        current_price=fill_p,
                    )
            elif order.side == OrderSide.SELL:
                self.balance += order.quantity * fill_p
                if sym in self.positions:
                    self.positions[sym].decrease(order.quantity, fill_p)
                    if self.positions[sym].quantity == Decimal("0"):
                        del self.positions[sym]

        return order

    async def cancel_order(self, order_id: str) -> bool:
        order = self.orders.get(order_id)
        if order and order.is_active:
            order.cancel()
            return True
        return False

    async def get_positions(self) -> Dict[str, Position]:
        return self.positions

    async def get_account_balance(self) -> Decimal:
        return self.balance


__all__ = [
    "AbstractBrokerInterface",
    "SimulatedPaperBroker",
]
