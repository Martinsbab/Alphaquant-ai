"""
AlphaQuant AI - Execution Engine Module

Asynchronous event-driven execution orchestrator supporting order routing, fill callbacks,
and algorithmic execution strategies (TWAP, VWAP, Market, Limit).
"""

from __future__ import annotations

import asyncio
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from decimal import Decimal
from typing import Dict, List, Optional

from alphaquant.domain.entities.order import Order
from alphaquant.domain.entities.portfolio import Portfolio
from alphaquant.domain.entities.trade import Trade
from alphaquant.domain.services.trading_domain_service import TradingDomainService
from alphaquant.shared.kernel.types import (
    OrderId,
    OrderStatus,
    OrderType,
    Symbol,
    Timestamp,
    now_utc,
)
from alphaquant.trading.broker.base import AbstractBroker, BrokerOrderResponse, ExecutionReport
from alphaquant.trading.validation.validator import TradeValidator, ValidationResult


class ExecutionAlgoStrategy(ABC):
    """Abstract base class for algorithmic order execution strategies."""

    def __init__(self, name: str) -> None:
        self.name = name

    @abstractmethod
    async def execute(
        self,
        order: Order,
        broker: AbstractBroker,
    ) -> List[BrokerOrderResponse]:
        """
        Execute an order according to the algorithmic strategy.

        Args:
            order: Order to execute.
            broker: Active Broker interface implementation.

        Returns:
            List of BrokerOrderResponse objects for submitted child orders.
        """
        ...


class DirectExecutionStrategy(ExecutionAlgoStrategy):
    """Direct immediate submission execution strategy for Market and Limit orders."""

    def __init__(self) -> None:
        super().__init__(name="DirectExecutionStrategy")

    async def execute(
        self,
        order: Order,
        broker: AbstractBroker,
    ) -> List[BrokerOrderResponse]:
        resp = await broker.submit_order(order)
        return [resp]


class TWAPExecutionStrategy(ExecutionAlgoStrategy):
    """
    Time-Weighted Average Price (TWAP) algorithmic execution strategy.

    Splits a parent order into equal child slices submitted periodically over a specified duration.
    """

    def __init__(self, num_slices: int = 5, interval_seconds: float = 1.0) -> None:
        super().__init__(name="TWAPExecutionStrategy")
        self.num_slices = max(1, num_slices)
        self.interval_seconds = max(0.1, interval_seconds)

    async def execute(
        self,
        order: Order,
        broker: AbstractBroker,
    ) -> List[BrokerOrderResponse]:
        responses: List[BrokerOrderResponse] = []
        slice_qty = order.quantity / Decimal(str(self.num_slices))

        for i in range(self.num_slices):
            child_order = Order(
                portfolio_id=order.portfolio_id,
                symbol=order.symbol,
                side=order.side,
                order_type=order.order_type,
                quantity=slice_qty,
                price=order.price,
                stop_price=order.stop_price,
                strategy_id=order.strategy_id,
            )
            resp = await broker.submit_order(child_order)
            responses.append(resp)

            if i < self.num_slices - 1:
                await asyncio.sleep(self.interval_seconds)

        return responses


class ExecutionEngine:
    """
    Main Execution Engine component.

    Coordinates pre-trade validation, order routing to broker, algorithmic execution,
    and fill processing back into the domain entities.
    """

    def __init__(
        self,
        broker: AbstractBroker,
        trading_service: Optional[TradingDomainService] = None,
        validator: Optional[TradeValidator] = None,
    ) -> None:
        self.broker: AbstractBroker = broker
        self.trading_service: TradingDomainService = trading_service or TradingDomainService()
        self.validator: TradeValidator = validator or TradeValidator()
        self._active_orders: Dict[OrderId, Order] = {}
        self._algo_strategies: Dict[OrderType, ExecutionAlgoStrategy] = {
            OrderType.MARKET: DirectExecutionStrategy(),
            OrderType.LIMIT: DirectExecutionStrategy(),
            OrderType.TWAP: TWAPExecutionStrategy(),
        }

        # Register execution report listener
        self.broker.register_execution_callback(self.handle_execution_report)

    def register_algo_strategy(self, order_type: OrderType, algo: ExecutionAlgoStrategy) -> None:
        """Register custom algorithmic execution strategy for an OrderType."""
        self._algo_strategies[order_type] = algo

    async def submit_order(
        self,
        order: Order,
        portfolio: Portfolio,
    ) -> ValidationResult:
        """
        Validate and submit an order through the execution pipeline.

        Args:
            order: Order aggregate root.
            portfolio: Portfolio entity placing the order.

        Returns:
            ValidationResult detailing validation status and rejection errors if any.
        """
        # Run pre-trade validation
        balance = await self.broker.get_account_balance()
        val_res = self.validator.validate_order(
            order=order,
            portfolio=portfolio,
            account_balance=balance,
        )

        if not val_res.is_valid:
            order.reject(reason="; ".join(val_res.errors))
            return val_res

        # Mark order as submitted internally
        order.submit()
        self._active_orders[order.id] = order

        # Select execution strategy
        algo = self._algo_strategies.get(order.order_type, DirectExecutionStrategy())

        try:
            responses = await algo.execute(order, self.broker)
            # Verify response status
            for resp in responses:
                if not resp.success:
                    val_res.add_error(f"Broker rejected order: {resp.message}")
                    if not order.is_terminal:
                        order.reject(reason=resp.message)
                    self._active_orders.pop(order.id, None)
                    break
        except Exception as err:
            import logging
            logging.getLogger("alphaquant.trading.execution").error(
                f"Failed to submit order {order.id}: {err}", exc_info=True
            )
            if not order.is_terminal:
                order.reject(reason=str(err))
            self._active_orders.pop(order.id, None)
            val_res.add_error(f"Execution error: {err}")

        return val_res

    async def cancel_order(self, order_id: OrderId) -> BrokerOrderResponse:
        """
        Cancel an active order at the broker.

        Args:
            order_id: Domain Order ID to cancel.

        Returns:
            BrokerOrderResponse with cancel status.
        """
        resp = await self.broker.cancel_order(order_id)
        if resp.success and order_id in self._active_orders:
            order = self._active_orders.pop(order_id)
            if not order.is_terminal:
                order.cancel(reason=resp.message or "Cancelled via execution engine")
        return resp

    async def handle_execution_report(self, report: ExecutionReport) -> None:
        """
        Callback handler invoked when the broker emits an ExecutionReport fill.

        Args:
            report: Execution report notification.
        """
        order = self._active_orders.get(report.order_id)
        if order is None:
            return

        # Some in-process brokers hold the same Order entity and apply the fill
        # before publishing its report. Do not apply that terminal fill twice.
        if order.is_terminal:
            self._active_orders.pop(order.id, None)
            return

        if report.fill_quantity > Decimal("0"):
            order.apply_fill(
                fill_quantity=report.fill_quantity,
                fill_price=report.fill_price,
                commission=report.commission.amount,
                currency=report.commission.currency,
            )

        if order.is_terminal and order.id in self._active_orders:
            del self._active_orders[order.id]


__all__ = [
    "ExecutionAlgoStrategy",
    "DirectExecutionStrategy",
    "TWAPExecutionStrategy",
    "ExecutionEngine",
]
