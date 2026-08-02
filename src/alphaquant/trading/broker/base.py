"""
AlphaQuant AI - Broker Interface Module

Defines the abstract broker interface, data contracts, order response objects,
and event callback signatures for live and paper broker integration adapters.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from typing import Awaitable, Callable, Dict, List, Optional

from alphaquant.domain.entities.order import Order
from alphaquant.domain.entities.position import Position
from alphaquant.shared.kernel.types import (
    Currency,
    Money,
    OrderId,
    OrderStatus,
    Symbol,
    Timestamp,
    now_utc,
)


@dataclass(frozen=True, slots=True)
class AccountBalance:
    """
    Represents trading account financial balance and margin status.

    Attributes:
        total_equity: Net asset value (cash + mark-to-market positions).
        cash_balance: Available unencumbered cash balance.
        buying_power: Total purchasing capacity considering margin.
        used_margin: Total margin held for active positions/orders.
        maintenance_margin: Minimum margin required to avoid margin call.
        currency: Base currency for accounting (default USD).
        timestamp: Time of balance snapshot.
    """

    total_equity: Money
    cash_balance: Money
    buying_power: Money
    used_margin: Money = field(default_factory=lambda: Money(amount=Decimal("0"), currency=Currency("USD")))
    maintenance_margin: Money = field(default_factory=lambda: Money(amount=Decimal("0"), currency=Currency("USD")))
    currency: Currency = Currency("USD")
    timestamp: Timestamp = field(default_factory=lambda: Timestamp(now_utc()))

    @property
    def free_margin(self) -> Money:
        """Calculate free unencumbered margin."""
        return self.total_equity - self.used_margin


@dataclass(frozen=True, slots=True)
class BrokerOrderResponse:
    """
    Response returned by broker API upon order placement, modification, or cancellation request.

    Attributes:
        success: True if request was accepted by the venue.
        order_id: Internal platform Order ID.
        broker_order_id: Broker/Exchange assigned order identifier.
        status: Order status returned by broker.
        message: Informational response message or rejection reason.
        timestamp: Timestamp of broker acknowledgment.
    """

    success: bool
    order_id: OrderId
    broker_order_id: Optional[str] = None
    status: OrderStatus = OrderStatus.PENDING
    message: str = ""
    timestamp: Timestamp = field(default_factory=lambda: Timestamp(now_utc()))


@dataclass(frozen=True, slots=True)
class ExecutionReport:
    """
    Execution fill update notification pushed by broker.

    Attributes:
        order_id: Internal platform Order ID.
        broker_order_id: Broker assigned order identifier.
        symbol: Traded symbol.
        fill_quantity: Executed quantity for this fill event.
        fill_price: Executed price for this fill event.
        commission: Commission fee assessed on execution.
        status: Updated order status post-fill.
        executed_at: Execution timestamp.
    """

    order_id: OrderId
    broker_order_id: str
    symbol: Symbol
    fill_quantity: Decimal
    fill_price: Decimal
    commission: Money
    status: OrderStatus
    executed_at: Timestamp = field(default_factory=lambda: Timestamp(now_utc()))


@dataclass(frozen=True, slots=True)
class OrderBookLevel:
    """Single price level entry in an order book."""

    price: Decimal
    quantity: Decimal
    order_count: Optional[int] = None


@dataclass(frozen=True, slots=True)
class OrderBookSnapshot:
    """
    Level-2 market depth snapshot for an asset.

    Attributes:
        symbol: Traded asset symbol.
        bids: Sorted list of bid price levels (highest to lowest).
        asks: Sorted list of ask price levels (lowest to highest).
        timestamp: Snapshot timestamp.
    """

    symbol: Symbol
    bids: List[OrderBookLevel]
    asks: List[OrderBookLevel]
    timestamp: Timestamp = field(default_factory=lambda: Timestamp(now_utc()))

    @property
    def top_bid(self) -> Optional[OrderBookLevel]:
        """Get best bid price level."""
        return self.bids[0] if self.bids else None

    @property
    def top_ask(self) -> Optional[OrderBookLevel]:
        """Get best ask price level."""
        return self.asks[0] if self.asks else None

    @property
    def spread(self) -> Optional[Decimal]:
        """Calculate bid-ask spread."""
        if self.top_bid and self.top_ask:
            return self.top_ask.price - self.top_bid.price
        return None


# Callback type for real-time execution fills
ExecutionCallback = Callable[[ExecutionReport], Awaitable[None]]


class AbstractBroker(ABC):
    """
    Abstract Base Class defining the unified Broker API contract.

    Supports asynchronous order execution, real-time market data subscriptions,
    account monitoring, and event-driven fill callbacks.
    """

    def __init__(self) -> None:
        self._execution_callbacks: List[ExecutionCallback] = []

    def register_execution_callback(self, callback: ExecutionCallback) -> None:
        """
        Register asynchronous callback for handling order execution reports.

        Args:
            callback: Async function receiving an ExecutionReport.
        """
        if callback not in self._execution_callbacks:
            self._execution_callbacks.append(callback)

    def unregister_execution_callback(self, callback: ExecutionCallback) -> None:
        """
        Unregister previously registered execution report callback.

        Args:
            callback: Async function to remove.
        """
        if callback in self._execution_callbacks:
            self._execution_callbacks.remove(callback)

    async def _notify_execution(self, report: ExecutionReport) -> None:
        """
        Internal dispatcher notifying registered execution callbacks.

        Args:
            report: Execution report event to publish.
        """
        for callback in self._execution_callbacks:
            try:
                await callback(report)
            except Exception as err:
                # Log callback failure without crashing the broker processing pipeline
                import logging
                logging.getLogger("alphaquant.trading.broker").error(
                    f"Execution callback error: {err}", exc_info=True
                )

    @abstractmethod
    async def connect(self) -> bool:
        """
        Establish connection to broker gateway or API web-sockets.

        Returns:
            True if connection established successfully.
        """
        ...

    @abstractmethod
    async def disconnect(self) -> bool:
        """
        Gracefully terminate broker connection.

        Returns:
            True if connection closed cleanly.
        """
        ...

    @abstractmethod
    async def is_connected(self) -> bool:
        """
        Check active broker connection status.

        Returns:
            True if broker connection is active.
        """
        ...

    @abstractmethod
    async def submit_order(self, order: Order) -> BrokerOrderResponse:
        """
        Submit a new order to the broker venue.

        Args:
            order: Domain Order aggregate root.

        Returns:
            BrokerOrderResponse indicating acknowledgment status.
        """
        ...

    @abstractmethod
    async def cancel_order(self, order_id: OrderId) -> BrokerOrderResponse:
        """
        Cancel an active order at the broker venue.

        Args:
            order_id: Domain Order ID to cancel.

        Returns:
            BrokerOrderResponse acknowledging cancellation.
        """
        ...

    @abstractmethod
    async def modify_order(
        self,
        order_id: OrderId,
        new_quantity: Optional[Decimal] = None,
        new_price: Optional[Decimal] = None,
    ) -> BrokerOrderResponse:
        """
        Modify quantity or price of an active order.

        Args:
            order_id: Active order ID to modify.
            new_quantity: Updated order quantity.
            new_price: Updated limit price.

        Returns:
            BrokerOrderResponse acknowledging modification.
        """
        ...

    @abstractmethod
    async def get_order_status(self, order_id: OrderId) -> BrokerOrderResponse:
        """
        Query current order status directly from broker.

        Args:
            order_id: Domain Order ID.

        Returns:
            BrokerOrderResponse with current status.
        """
        ...

    @abstractmethod
    async def get_account_balance(self) -> AccountBalance:
        """
        Fetch real-time account cash balance and margin status.

        Returns:
            AccountBalance domain DTO snapshot.
        """
        ...

    @abstractmethod
    async def get_positions(self) -> Dict[Symbol, Position]:
        """
        Query active open positions currently held at the broker.

        Returns:
            Dictionary mapping Symbol to Position entity.
        """
        ...

    @abstractmethod
    async def subscribe_market_data(self, symbols: List[Symbol]) -> bool:
        """
        Subscribe to live market data ticks for given symbols.

        Args:
            symbols: List of symbols to monitor.

        Returns:
            True if subscription succeeded.
        """
        ...

    @abstractmethod
    async def unsubscribe_market_data(self, symbols: List[Symbol]) -> bool:
        """
        Unsubscribe from live market data stream.

        Args:
            symbols: List of symbols to unsubscribe.

        Returns:
            True if unsubscription succeeded.
        """
        ...


__all__ = [
    "AccountBalance",
    "BrokerOrderResponse",
    "ExecutionReport",
    "OrderBookLevel",
    "OrderBookSnapshot",
    "ExecutionCallback",
    "AbstractBroker",
]
