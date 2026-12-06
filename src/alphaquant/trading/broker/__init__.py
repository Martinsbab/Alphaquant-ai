"""
AlphaQuant AI - Broker Subsystem

Unified broker infrastructure supporting live, paper, and multi-venue real broker adapters:
- OANDA v20 (Forex)
- MetaTrader 5 (Forex/CFD)
- Interactive Brokers (Multi-Asset)
- FIX Protocol (Institutional ECN)
- CCXT (Crypto)
"""

from alphaquant.trading.broker.base import (
    AbstractBroker,
    AccountBalance,
    BrokerOrderResponse,
    ExecutionReport,
    OrderBookLevel,
    OrderBookSnapshot,
)
from alphaquant.trading.broker.factory import BrokerFactory, BrokerType
from alphaquant.trading.broker.adapters import (
    OandaBrokerAdapter,
    MT5BrokerAdapter,
    IBKRBrokerAdapter,
    FIXBrokerAdapter,
    CCXTBrokerAdapter,
)

__all__ = [
    "AbstractBroker",
    "AccountBalance",
    "BrokerOrderResponse",
    "ExecutionReport",
    "OrderBookLevel",
    "OrderBookSnapshot",
    "BrokerFactory",
    "BrokerType",
    "OandaBrokerAdapter",
    "MT5BrokerAdapter",
    "IBKRBrokerAdapter",
    "FIXBrokerAdapter",
    "CCXTBrokerAdapter",
]
