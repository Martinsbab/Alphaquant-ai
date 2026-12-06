"""
AlphaQuant AI - Real Broker Infrastructure Adapters Package

Provides concrete broker adapters implementing AbstractBroker:
- OandaBrokerAdapter (OANDA v20 REST & Streaming API for Forex)
- MT5BrokerAdapter (MetaTrader 5 Python IPC for Forex & CFDs)
- IBKRBrokerAdapter (Interactive Brokers TWS / Gateway for Multi-Asset)
- FIXBrokerAdapter (QuickFIX / FIX 4.2 / 4.4 Protocol for Institutional ECNs)
- CCXTBrokerAdapter (CCXT Unified Interface for 100+ Crypto Exchanges)
"""

from alphaquant.trading.broker.adapters.ccxt_adapter import CCXTBrokerAdapter
from alphaquant.trading.broker.adapters.fix import FIXBrokerAdapter
from alphaquant.trading.broker.adapters.ibkr import IBKRBrokerAdapter
from alphaquant.trading.broker.adapters.mt5 import MT5BrokerAdapter
from alphaquant.trading.broker.adapters.oanda import OandaBrokerAdapter

__all__ = [
    "OandaBrokerAdapter",
    "MT5BrokerAdapter",
    "IBKRBrokerAdapter",
    "FIXBrokerAdapter",
    "CCXTBrokerAdapter",
]
