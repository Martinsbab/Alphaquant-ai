"""
AlphaQuant AI - Quantitative Trading Platform with AI/ML Integration

A production-grade platform for quantitative research, strategy development,
portfolio optimization, and automated trading.
"""

__version__ = "0.1.0"
__author__ = "AlphaQuant AI Team"
__email__ = "team@alphaquant.ai"
__license__ = "MIT"

# Core imports
from alphaquant.shared.kernel import (
    EntityId,
    Symbol,
    Price,
    Quantity,
    Timestamp,
    Currency,
    Exchange,
    OrderId,
    TradeId,
    PortfolioId,
    StrategyId,
    SignalId,
    RiskLimitId,
    CorrelationId,
    Money,
    PriceValue,
    QuantityValue,
    Percentage,
    OrderSide,
    OrderType,
    OrderStatus,
    TimeInForce,
    AssetClass,
    MarketDataType,
    SignalDirection,
    SignalStrength,
    OptimizationMethod,
    RiskModel,
    CostModel,
)

from alphaquant.config import get_settings, Settings

__all__ = [
    "__version__",
    "__author__",
    "__email__",
    "__license__",
    # Types
    "EntityId",
    "Symbol",
    "Price",
    "Quantity",
    "Timestamp",
    "Currency",
    "Exchange",
    "OrderId",
    "TradeId",
    "PortfolioId",
    "StrategyId",
    "SignalId",
    "RiskLimitId",
    "CorrelationId",
    # Value Objects
    "Money",
    "PriceValue",
    "QuantityValue",
    "Percentage",
    # Enums
    "OrderSide",
    "OrderType",
    "OrderStatus",
    "TimeInForce",
    "AssetClass",
    "MarketDataType",
    "SignalDirection",
    "SignalStrength",
    "OptimizationMethod",
    "RiskModel",
    "CostModel",
    # Config
    "get_settings",
    "Settings",
]