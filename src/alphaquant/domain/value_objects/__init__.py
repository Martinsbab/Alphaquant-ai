"""
AlphaQuant AI - Domain Value Objects

Immutable value objects representing core domain concepts.
Value objects have no identity and are compared by their attributes.
"""

from __future__ import annotations

from alphaquant.domain.value_objects.money import Money, Price, Quantity
from alphaquant.domain.value_objects.percentage import Percentage, BasisPoints
from alphaquant.domain.value_objects.identifiers import (
    EntityId,
    SymbolId,
    OrderId,
    TradeId,
    PortfolioId,
    StrategyId,
    SignalId,
    AccountId,
    CorrelationId,
)
from alphaquant.domain.value_objects.market_data import (
    OHLCV,
    Bar,
    Tick,
    OrderBookSnapshot,
    MarketSnapshot,
)
from alphaquant.domain.value_objects.trading import (
    OrderSide,
    OrderType,
    OrderStatus,
    TimeInForce,
    PositionSide,
    SignalDirection,
    SignalStrength,
    SignalType,
    AssetClass,
    Exchange,
    Currency,
)
from alphaquant.domain.value_objects.risk import (
    RiskLimit,
    PositionLimit,
    DrawdownLimit,
    VaRLimit,
    ConcentrationLimit,
)
from alphaquant.domain.value_objects.portfolio import (
    PortfolioWeight,
    AllocationTarget,
    RebalanceInstruction,
    OptimizationResult,
)
from alphaquant.domain.value_objects.strategy import (
    StrategyParameter,
    StrategyConfig,
    BacktestConfig,
    OptimizationConfig,
)

__all__ = [
    # Money & Quantities
    "Money",
    "Price",
    "Quantity",
    # Percentages
    "Percentage",
    "BasisPoints",
    # Identifiers
    "EntityId",
    "SymbolId",
    "OrderId",
    "TradeId",
    "PortfolioId",
    "StrategyId",
    "SignalId",
    "AccountId",
    "CorrelationId",
    # Market Data
    "OHLCV",
    "Bar",
    "Tick",
    "OrderBookSnapshot",
    "MarketSnapshot",
    # Trading Enums
    "OrderSide",
    "OrderType",
    "OrderStatus",
    "TimeInForce",
    "PositionSide",
    "SignalDirection",
    "SignalStrength",
    "SignalType",
    "AssetClass",
    "Exchange",
    "Currency",
    # Risk
    "RiskLimit",
    "PositionLimit",
    "DrawdownLimit",
    "VaRLimit",
    "ConcentrationLimit",
    # Portfolio
    "PortfolioWeight",
    "AllocationTarget",
    "RebalanceInstruction",
    "OptimizationResult",
    # Strategy
    "StrategyParameter",
    "StrategyConfig",
    "BacktestConfig",
    "OptimizationConfig",
]