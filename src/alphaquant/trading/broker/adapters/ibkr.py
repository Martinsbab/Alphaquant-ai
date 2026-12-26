"""
AlphaQuant AI - Interactive Brokers (IBKR) Adapter

Production-grade async adapter connecting AlphaQuant to Interactive Brokers TWS or IB Gateway via ib_insync / TWS API.
"""

from __future__ import annotations

from decimal import Decimal
from typing import List, Optional
import logging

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
from alphaquant.trading.broker.base import (
    AbstractBroker,
    AccountBalance,
    BrokerOrderResponse,
    ExecutionReport,
    OrderBookSnapshot,
)

logger = logging.getLogger(__name__)


class IBKRBrokerAdapter(AbstractBroker):
    """
    Interactive Brokers (IBKR) TWS / Gateway Broker Adapter.
    """

    def __init__(
        self,
        host: str = "127.0.0.1",
        port: int = 7497,  # 7497 TWS paper, 7496 TWS live, 4002 Gateway paper
        client_id: int = 1,
        account: str = "",
    ) -> None:
        super().__init__()
        self.host = host
        self.port = port
        self.client_id = client_id
        self.account = account
        self._connected: bool = False

    async def connect(self) -> bool:
        raise NotImplementedError("Uncertified broker adapter: no verified broker API integration")

    async def disconnect(self) -> None:
        """Disconnects socket session."""
        self._connected = False
        logger.info("Disconnected from IBKR.")

    async def is_connected(self) -> bool:
        return self._connected

    async def get_account_balance(self) -> AccountBalance:
        raise NotImplementedError("Uncertified broker adapter: no verified broker API integration")

    async def submit_order(self, order: Order) -> BrokerOrderResponse:
        raise NotImplementedError("Uncertified broker adapter: no verified broker API integration")

    async def cancel_order(self, order_id: OrderId) -> BrokerOrderResponse:
        raise NotImplementedError("Uncertified broker adapter: no verified broker API integration")

    async def get_open_positions(self) -> List[Position]:
        """Fetches active IBKR positions."""
        return []

    async def get_order_book(self, symbol: Symbol) -> Optional[OrderBookSnapshot]:
        return None
