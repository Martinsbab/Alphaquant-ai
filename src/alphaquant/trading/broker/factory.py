"""
AlphaQuant AI - Broker Factory and Registry

Provides a unified factory and registry interface for instantiating and resolving
broker adapters dynamically via configuration without coupling application code to specific broker implementations.
"""

from __future__ import annotations

from enum import Enum
from typing import Dict, Any, Type, Optional
import logging

from alphaquant.trading.broker.base import AbstractBroker
from alphaquant.trading.broker.adapters.oanda import OandaBrokerAdapter
from alphaquant.trading.broker.adapters.mt5 import MT5BrokerAdapter
from alphaquant.trading.broker.adapters.ibkr import IBKRBrokerAdapter
from alphaquant.trading.broker.adapters.fix import FIXBrokerAdapter
from alphaquant.trading.broker.adapters.ccxt_adapter import CCXTBrokerAdapter

logger = logging.getLogger(__name__)


class BrokerType(str, Enum):
    OANDA = "oanda"
    MT5 = "mt5"
    IBKR = "ibkr"
    FIX = "fix"
    CCXT = "ccxt"


class BrokerFactory:
    """
    Factory creating instances of AbstractBroker adapters dynamically.
    Ensures Dependency Inversion (SOLID D-Principle): callers depend only on AbstractBroker.
    """

    _registry: Dict[BrokerType, Type[AbstractBroker]] = {
        BrokerType.OANDA: OandaBrokerAdapter,
        BrokerType.MT5: MT5BrokerAdapter,
        BrokerType.IBKR: IBKRBrokerAdapter,
        BrokerType.FIX: FIXBrokerAdapter,
        BrokerType.CCXT: CCXTBrokerAdapter,
    }

    @classmethod
    def register_broker(cls, broker_type: BrokerType, broker_class: Type[AbstractBroker]) -> None:
        """Allows dynamic registration of custom third-party broker adapters."""
        cls._registry[broker_type] = broker_class
        logger.info(f"Registered custom broker adapter '{broker_type.value}' -> {broker_class.__name__}")

    @classmethod
    def create_broker(cls, broker_type: str | BrokerType, config: Dict[str, Any]) -> AbstractBroker:
        """
        Instantiates a concrete broker adapter matching broker_type.

        :param broker_type: Broker identifier string or BrokerType enum
        :param config: Keyword parameters passed to the broker constructor
        :return: AbstractBroker instance satisfying the unified broker interface
        """
        if isinstance(broker_type, str):
            try:
                b_enum = BrokerType(broker_type.lower())
            except ValueError:
                raise ValueError(
                    f"Unsupported broker_type '{broker_type}'. "
                    f"Supported types: {[b.value for b in BrokerType]}"
                )
        else:
            b_enum = broker_type

        if b_enum not in cls._registry:
            raise ValueError(f"Broker adapter for '{b_enum.value}' is not registered.")

        # Registered adapters are scaffolds that synthesize fills and balances.
        # A listing is not certification to connect to a broker.
        raise NotImplementedError(f"Broker adapter '{b_enum.value}' is not certified for execution")
