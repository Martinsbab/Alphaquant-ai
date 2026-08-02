"""
AlphaQuant AI - Domain Layer Package

Core domain models, entities, value objects, domain services, events, ports, and exceptions.
"""

from alphaquant.domain.entities import (
    Asset,
    Order,
    Portfolio,
    Position,
    Signal,
    Strategy,
    Trade,
)
from alphaquant.domain.events import (
    DomainEvent,
    OrderCancelledEvent,
    OrderCreatedEvent,
    OrderFilledEvent,
    OrderRejectedEvent,
    OrderSubmittedEvent,
    PortfolioRebalancedEvent,
    PositionClosedEvent,
    PositionOpenedEvent,
    PositionUpdatedEvent,
    RiskLimitExceededEvent,
    SignalGeneratedEvent,
)
from alphaquant.domain.exceptions import (
    AssetNotFoundError,
    InvalidOrderError,
    InvalidStrategyStateError,
    OrderExecutionError,
    PortfolioOptimizationError,
    PositionNotFoundError,
    RiskLimitViolationError,
    SignalGenerationError,
)
from alphaquant.domain.ports import (
    AssetRepositoryPort,
    ExecutionPort,
    MarketDataPort,
    OrderRepositoryPort,
    PortfolioOptimizerPort,
    PortfolioRepositoryPort,
    PositionRepositoryPort,
    RiskManagerPort,
    SignalRepositoryPort,
    StrategyRepositoryPort,
    TradeRepositoryPort,
)
from alphaquant.domain.services import (
    PortfolioDomainService,
    RiskDomainService,
    TradingDomainService,
)

__all__ = [
    # Entities
    "Asset",
    "Order",
    "Portfolio",
    "Position",
    "Signal",
    "Strategy",
    "Trade",
    # Events
    "DomainEvent",
    "OrderCreatedEvent",
    "OrderSubmittedEvent",
    "OrderFilledEvent",
    "OrderCancelledEvent",
    "OrderRejectedEvent",
    "PositionOpenedEvent",
    "PositionUpdatedEvent",
    "PositionClosedEvent",
    "SignalGeneratedEvent",
    "PortfolioRebalancedEvent",
    "RiskLimitExceededEvent",
    # Exceptions
    "AssetNotFoundError",
    "InvalidOrderError",
    "OrderExecutionError",
    "PositionNotFoundError",
    "RiskLimitViolationError",
    "PortfolioOptimizationError",
    "InvalidStrategyStateError",
    "SignalGenerationError",
    # Ports
    "AssetRepositoryPort",
    "OrderRepositoryPort",
    "TradeRepositoryPort",
    "PositionRepositoryPort",
    "PortfolioRepositoryPort",
    "StrategyRepositoryPort",
    "SignalRepositoryPort",
    "MarketDataPort",
    "ExecutionPort",
    "RiskManagerPort",
    "PortfolioOptimizerPort",
    # Services
    "PortfolioDomainService",
    "RiskDomainService",
    "TradingDomainService",
]
