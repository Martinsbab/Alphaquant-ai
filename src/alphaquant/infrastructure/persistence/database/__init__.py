"""
AlphaQuant AI - Database Package

Database infrastructure layer providing SQLAlchemy 2.x async ORM,
repository pattern, and declarative models for quantitative trading.
"""

from alphaquant.infrastructure.persistence.database.database import (
    DatabaseManager,
    get_database_manager,
    close_database_manager,
)
from alphaquant.infrastructure.persistence.database.base import Base, TimestampMixin, SoftDeleteMixin
from alphaquant.infrastructure.persistence.database.models import (
    User,
    Portfolio,
    Strategy,
    Trade,
    Position,
    MarketData,
    MarketCandle,
    TechnicalIndicator,
    MarketStructure,
    FeatureDataset,
    BacktestResult,
    Signal,
    Order,
    Account,
    Symbol,
)
from alphaquant.infrastructure.persistence.database.schema import (
    create_all_tables,
    drop_all_tables,
    init_db,
    get_table_names,
)
from alphaquant.infrastructure.persistence.database.repositories import (
    Repository,
    UserRepository,
    PortfolioRepository,
    StrategyRepository,
    TradeRepository,
    PositionRepository,
    MarketDataRepository,
    SignalRepository,
    OrderRepository,
    AccountRepository,
    SymbolRepository,
)

__all__ = [
    # Database management
    "DatabaseManager",
    "get_database_manager",
    "close_database_manager",
    # Base models
    "Base",
    "TimestampMixin",
    "SoftDeleteMixin",
    # Domain models
    "User",
    "Portfolio",
    "Strategy",
    "Trade",
    "Position",
    "MarketData",
    "MarketCandle",
    "TechnicalIndicator",
    "MarketStructure",
    "FeatureDataset",
    "BacktestResult",
    "Signal",
    "Order",
    "Account",
    "Symbol",
    # Schema utilities
    "create_all_tables",
    "drop_all_tables",
    "init_db",
    "get_table_names",
    # Repositories
    "Repository",
    "UserRepository",
    "PortfolioRepository",
    "StrategyRepository",
    "TradeRepository",
    "PositionRepository",
    "MarketDataRepository",
    "SignalRepository",
    "OrderRepository",
    "AccountRepository",
    "SymbolRepository",
]

__version__ = "0.1.0"