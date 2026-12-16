"""
AlphaQuant AI - Paper Trading Module

Implements simulated broker execution engine with realistic market friction simulation
(slippage models, latency delay, matching engine) for paper trading and forward testing.
"""

from __future__ import annotations

import asyncio
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from decimal import Decimal
from typing import Dict, List, Optional

from alphaquant.domain.entities.order import Order
from alphaquant.domain.entities.portfolio import Portfolio
from alphaquant.domain.entities.position import Position
from alphaquant.shared.kernel.types import (
    Currency,
    Money,
    OrderId,
    OrderSide,
    OrderStatus,
    OrderType,
    Symbol,
    Timestamp,
    now_utc,
)
from alphaquant.shared.kernel.utils import generate_id, round_price
from alphaquant.trading.broker.base import (
    AbstractBroker,
    AccountBalance,
    BrokerOrderResponse,
    ExecutionReport,
)


class SlippageModel(ABC):
    """Abstract interface for execution slippage models."""

    @abstractmethod
    def calculate_slippage(self, price: Decimal, quantity: Decimal, side: OrderSide) -> Decimal:
        """
        Calculate execution price adjusted for market impact and slippage.

        Args:
            price: Benchmark market price.
            quantity: Order fill quantity.
            side: Order side (BUY/SELL).

        Returns:
            Adjusted fill price.
        """
        ...


class FixedSlippageModel(SlippageModel):
    """Applies a constant percentage slippage penalty (e.g. 5 bps)."""

    def __init__(self, slippage_bps: float = 5.0) -> None:
        self.slippage_rate = Decimal(str(slippage_bps)) / Decimal("10000")

    def calculate_slippage(self, price: Decimal, quantity: Decimal, side: OrderSide) -> Decimal:
        penalty = price * self.slippage_rate
        if side == OrderSide.BUY:
            return round_price(price + penalty)
        return round_price(price - penalty)


class PaperBroker(AbstractBroker):
    """
    Simulated Broker implementation for paper trading environment.

    Maintains simulated account balance, order queue, position ledger,
    and executes orders against market price ticks using configurable slippage models.
    """

    def __init__(
        self,
        initial_cash: Decimal = Decimal("100000.00"),
        commission_rate: Decimal = Decimal("0.001"),  # 0.1% commission
        slippage_model: Optional[SlippageModel] = None,
    ) -> None:
        super().__init__()
        self._connected: bool = False
        self._cash_balance: Decimal = initial_cash
        self._commission_rate: Decimal = commission_rate
        self.slippage_model: SlippageModel = slippage_model or FixedSlippageModel()
        self._active_orders: Dict[OrderId, Order] = {}
        self._seen_order_ids: set[OrderId] = set()
        self._positions: Dict[Symbol, Position] = {}
        self._latest_prices: Dict[Symbol, Decimal] = {}
        self._subscribed_symbols: set[Symbol] = set()

    async def connect(self) -> bool:
        self._connected = True
        return True

    async def disconnect(self) -> bool:
        self._connected = False
        return True

    async def is_connected(self) -> bool:
        return self._connected

    async def get_account_balance(self) -> AccountBalance:
        pos_value = sum(
            pos.quantity * self._latest_prices.get(pos.symbol, pos.average_entry_price)
            for pos in self._positions.values()
        )
        total_eq = self._cash_balance + pos_value
        usd = Currency("USD")
        return AccountBalance(
            total_equity=Money(amount=total_eq, currency=usd),
            cash_balance=Money(amount=self._cash_balance, currency=usd),
            buying_power=Money(amount=self._cash_balance, currency=usd),
            currency=usd,
        )

    async def get_positions(self) -> Dict[Symbol, Position]:
        return self._positions.copy()

    async def subscribe_market_data(self, symbols: List[Symbol]) -> bool:
        self._subscribed_symbols.update(symbols)
        return True

    async def unsubscribe_market_data(self, symbols: List[Symbol]) -> bool:
        self._subscribed_symbols.difference_update(symbols)
        return True

    async def submit_order(self, order: Order) -> BrokerOrderResponse:
        if not self._connected:
            return BrokerOrderResponse(
                success=False,
                order_id=order.id,
                status=OrderStatus.REJECTED,
                message="PaperBroker disconnected",
            )

        if order.id in self._seen_order_ids or order.status not in (OrderStatus.PENDING, OrderStatus.SUBMITTED):
            return BrokerOrderResponse(
                success=False, order_id=order.id, status=OrderStatus.REJECTED,
                message="Duplicate or previously submitted paper order",
            )
        if order.order_type not in (OrderType.MARKET, OrderType.LIMIT):
            return BrokerOrderResponse(
                success=False, order_id=order.id, status=OrderStatus.REJECTED,
                message="PaperBroker supports only market and limit orders",
            )
        if order.side == OrderSide.SELL:
            position = self._positions.get(order.symbol)
            if position is None or position.quantity < order.quantity:
                return BrokerOrderResponse(
                    success=False, order_id=order.id, status=OrderStatus.REJECTED,
                    message="Insufficient paper position for sell order",
                )

        if order.status == OrderStatus.PENDING:
            order.submit()
        self._seen_order_ids.add(order.id)
        self._active_orders[order.id] = order
        broker_id = f"PAPER-{str(generate_id())[:8]}"

        # Check if immediate fill is possible using latest market price
        latest_price = self._latest_prices.get(order.symbol)
        if latest_price is not None and self._matches(order, latest_price):
            await self._try_fill_order(order, latest_price, broker_id)

        if order.status == OrderStatus.REJECTED:
            return BrokerOrderResponse(
                success=False, order_id=order.id, broker_order_id=broker_id,
                status=OrderStatus.REJECTED, message="Insufficient paper cash or position",
            )

        return BrokerOrderResponse(
            success=True,
            order_id=order.id,
            broker_order_id=broker_id,
            status=order.status,
            message="Order accepted by PaperBroker",
        )

    async def cancel_order(self, order_id: OrderId) -> BrokerOrderResponse:
        if order_id in self._active_orders:
            order = self._active_orders.pop(order_id)
            order.cancel("Cancelled by user")
            return BrokerOrderResponse(
                success=True,
                order_id=order_id,
                status=OrderStatus.CANCELLED,
                message="Order cancelled",
            )
        return BrokerOrderResponse(
            success=False,
            order_id=order_id,
            status=OrderStatus.REJECTED,
            message="Order not found",
        )

    async def modify_order(
        self,
        order_id: OrderId,
        new_quantity: Optional[Decimal] = None,
        new_price: Optional[Decimal] = None,
    ) -> BrokerOrderResponse:
        if order_id not in self._active_orders:
            return BrokerOrderResponse(
                success=False,
                order_id=order_id,
                status=OrderStatus.REJECTED,
                message="Order not found",
            )
        order = self._active_orders[order_id]
        if new_quantity is not None and (new_quantity <= Decimal("0") or new_quantity < order.filled_quantity):
            return BrokerOrderResponse(
                success=False, order_id=order_id, status=OrderStatus.REJECTED,
                message="Modified quantity must be positive and cover existing fills",
            )
        if new_price is not None and new_price <= Decimal("0"):
            return BrokerOrderResponse(
                success=False, order_id=order_id, status=OrderStatus.REJECTED,
                message="Modified price must be positive",
            )
        if new_quantity is not None and order.side == OrderSide.SELL:
            position = self._positions.get(order.symbol)
            if position is None or position.quantity < new_quantity:
                return BrokerOrderResponse(
                    success=False, order_id=order_id, status=OrderStatus.REJECTED,
                    message="Insufficient paper position for modified sell order",
                )
        if new_quantity is not None:
            order.quantity = new_quantity
        if new_price is not None:
            order.price = new_price
        return BrokerOrderResponse(
            success=True,
            order_id=order_id,
            status=order.status,
            message="Order modified",
        )

    async def get_order_status(self, order_id: OrderId) -> BrokerOrderResponse:
        if order_id in self._active_orders:
            order = self._active_orders[order_id]
            return BrokerOrderResponse(
                success=True,
                order_id=order_id,
                status=order.status,
            )
        return BrokerOrderResponse(
            success=False,
            order_id=order_id,
            status=OrderStatus.REJECTED,
            message="Order not found",
        )

    async def on_market_tick(self, symbol: Symbol, price: Decimal) -> None:
        """
        Receive market tick price update and evaluate pending orders for fill matching.

        Args:
            symbol: Asset symbol.
            price: Current tick market price.
        """
        if price <= Decimal("0"):
            raise ValueError("Paper market tick price must be positive")
        self._latest_prices[symbol] = price
        active_list = list(self._active_orders.values())

        for order in active_list:
            if order.symbol == symbol and order.is_active:
                if self._matches(order, price):
                    broker_id = f"PAPER-{str(generate_id())[:8]}"
                    await self._try_fill_order(order, price, broker_id)

    @staticmethod
    def _matches(order: Order, price: Decimal) -> bool:
        if order.order_type == OrderType.MARKET:
            return True
        return bool(
            order.order_type == OrderType.LIMIT and order.price is not None
            and ((order.side == OrderSide.BUY and price <= order.price)
                 or (order.side == OrderSide.SELL and price >= order.price))
        )

    async def _try_fill_order(self, order: Order, base_price: Decimal, broker_id: str) -> None:
        fill_qty = order.remaining_quantity
        if fill_qty <= Decimal("0"):
            self._active_orders.pop(order.id, None)
            return

        fill_price = self.slippage_model.calculate_slippage(base_price, fill_qty, order.side)
        cost = fill_qty * fill_price
        comm_amount = round_price(cost * self._commission_rate)

        # Check cash balance for BUY
        if order.side == OrderSide.BUY:
            total_req = cost + comm_amount
            if total_req > self._cash_balance:
                order.reject("Insufficient paper cash balance")
                self._active_orders.pop(order.id, None)
                return
            self._cash_balance -= total_req
        else:
            position = self._positions.get(order.symbol)
            if position is None or position.quantity < fill_qty:
                order.reject("Insufficient paper position for sell order")
                self._active_orders.pop(order.id, None)
                return
            self._cash_balance += (cost - comm_amount)

        # Apply fill on order entity directly
        order.apply_fill(
            fill_quantity=fill_qty,
            fill_price=fill_price,
            commission=comm_amount,
        )

        # Update broker positions
        current_pos = self._positions.get(order.symbol)
        if current_pos is None:
            if order.side == OrderSide.BUY:
                self._positions[order.symbol] = Position(
                    portfolio_id=order.portfolio_id,
                    symbol=order.symbol,
                    quantity=fill_qty,
                    average_entry_price=fill_price,
                    current_price=fill_price,
                )
        else:
            if order.side == OrderSide.BUY:
                new_qty = current_pos.quantity + fill_qty
                avg_p = ((current_pos.quantity * current_pos.average_entry_price) + cost) / new_qty
                current_pos.quantity = new_qty
                current_pos.average_entry_price = round_price(avg_p)
                current_pos.current_price = fill_price
            else:
                new_qty = current_pos.quantity - fill_qty
                current_pos.realized_pnl_amount += (fill_price - current_pos.average_entry_price) * fill_qty
                if new_qty == Decimal("0"):
                    del self._positions[order.symbol]
                else:
                    current_pos.quantity = new_qty
                    current_pos.current_price = fill_price

        report = ExecutionReport(
            order_id=order.id,
            broker_order_id=broker_id,
            symbol=order.symbol,
            fill_quantity=fill_qty,
            fill_price=fill_price,
            commission=Money(amount=comm_amount, currency=Currency("USD")),
            status=order.status,
        )

        if order.is_terminal:
            self._active_orders.pop(order.id, None)

        await self._notify_execution(report)


__all__ = [
    "SlippageModel",
    "FixedSlippageModel",
    "PaperBroker",
]
