"""
AlphaQuant AI - Execution Engine (Trading Engine)

Real-time execution engine routing orders to active broker interfaces and handling status updates.
"""

from __future__ import annotations

from typing import Dict, List, Optional
import logging

from alphaquant.domain.entities.order import Order
from alphaquant.domain.services.trading.broker_interface import AbstractBrokerInterface

logger = logging.getLogger(__name__)


class LiveExecutionEngine:
    """
    Execution Engine routing orders to broker adapters.
    """

    def __init__(self, broker: AbstractBrokerInterface) -> None:
        self.broker = broker
        self.executed_orders: List[Order] = []

    async def execute_order(self, order: Order) -> Order:
        """
        Submit and execute an order through the broker interface.

        Args:
            order: Order aggregate root entity.

        Returns:
            Executed Order entity.
        """
        logger.info(f"Submitting order {order.id} ({order.side.value} {order.quantity} {order.symbol}) to broker")
        executed = await self.broker.submit_order(order)
        self.executed_orders.append(executed)
        return executed

    async def cancel_order(self, order_id: str) -> bool:
        """Cancel an active order via broker interface."""
        return await self.broker.cancel_order(order_id)


__all__ = ["LiveExecutionEngine"]
