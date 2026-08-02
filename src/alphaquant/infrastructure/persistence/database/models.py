"""
AlphaQuant AI - Declarative Database Models

Core SQLAlchemy 2.x declarative models for the quantitative trading platform.
Includes: User, Portfolio, Strategy, Position, Order, Trade, Signal, MarketData, Account, Symbol.
Fully compatible with SQLite and PostgreSQL.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from decimal import Decimal
from typing import Any, List, Optional

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Enum as SQLEnum,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from alphaquant.infrastructure.persistence.database.base import (
    AuditableModel,
    Base,
    BaseModel,
    SoftDeletableModel,
)
from alphaquant.shared.kernel.types import (
    AssetClass,
    OrderSide,
    OrderStatus,
    OrderType,
    SignalDirection,
    SignalStrength,
    TimeInForce,
)


class User(AuditableModel):
    """User account model for authentication and portfolio ownership."""

    __tablename__ = "users"

    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    username: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, index=True)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    full_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_superuser: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    api_key_hash: Mapped[Optional[str]] = mapped_column(String(255), nullable=True, unique=True, index=True)

    # Relationships
    portfolios: Mapped[List[Portfolio]] = relationship("Portfolio", back_populates="owner", cascade="all, delete-orphan")
    strategies: Mapped[List[Strategy]] = relationship("Strategy", back_populates="owner", cascade="all, delete-orphan")
    accounts: Mapped[List[Account]] = relationship("Account", back_populates="owner", cascade="all, delete-orphan")
    created_signals: Mapped[List[Signal]] = relationship("Signal", back_populates="creator")


class Account(BaseModel):
    """Trading account model linked to external brokers/exchanges."""

    __tablename__ = "accounts"

    name: Mapped[str] = mapped_column(String(100), nullable=False)
    broker_name: Mapped[str] = mapped_column(String(50), nullable=False)
    account_number: Mapped[str] = mapped_column(String(100), nullable=False, unique=True)
    currency: Mapped[str] = mapped_column(String(10), default="USD", nullable=False)
    is_paper: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    owner_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)

    owner: Mapped[User] = relationship("User", back_populates="accounts")
    portfolios: Mapped[List[Portfolio]] = relationship("Portfolio", back_populates="account")


class Portfolio(SoftDeletableModel):
    """Portfolio model representing an asset allocation container."""

    __tablename__ = "portfolios"

    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    base_currency: Mapped[str] = mapped_column(String(10), default="USD", nullable=False)
    cash_balance: Mapped[Decimal] = mapped_column(Numeric(20, 8), default=Decimal("100000.00"), nullable=False)
    owner_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    account_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("accounts.id", ondelete="SET NULL"), nullable=True)

    owner: Mapped[User] = relationship("User", back_populates="portfolios")
    account: Mapped[Optional[Account]] = relationship("Account", back_populates="portfolios")
    positions: Mapped[List[Position]] = relationship("Position", back_populates="portfolio", cascade="all, delete-orphan")
    orders: Mapped[List[Order]] = relationship("Order", back_populates="portfolio", cascade="all, delete-orphan")
    trades: Mapped[List[Trade]] = relationship("Trade", back_populates="portfolio", cascade="all, delete-orphan")


class Symbol(BaseModel):
    """Market symbol reference model."""

    __tablename__ = "symbols"

    ticker: Mapped[str] = mapped_column(String(20), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    asset_class: Mapped[str] = mapped_column(String(50), default="EQUITY", nullable=False)
    exchange: Mapped[str] = mapped_column(String(50), default="NASDAQ", nullable=False)
    currency: Mapped[str] = mapped_column(String(10), default="USD", nullable=False)
    tick_size: Mapped[Decimal] = mapped_column(Numeric(10, 6), default=Decimal("0.01"), nullable=False)
    lot_size: Mapped[Decimal] = mapped_column(Numeric(10, 4), default=Decimal("1.0"), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class Strategy(BaseModel):
    """Quantitative trading strategy configuration model."""

    __tablename__ = "strategies"

    name: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    category: Mapped[str] = mapped_column(String(50), default="Quantitative", nullable=False)
    parameters_json: Mapped[Optional[str]] = mapped_column(Text, default="{}", nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    owner_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)

    owner: Mapped[User] = relationship("User", back_populates="strategies")
    orders: Mapped[List[Order]] = relationship("Order", back_populates="strategy")
    signals: Mapped[List[Signal]] = relationship("Signal", back_populates="strategy", cascade="all, delete-orphan")
    backtest_results: Mapped[List[BacktestResult]] = relationship("BacktestResult", back_populates="strategy", cascade="all, delete-orphan")

    @property
    def parameters(self) -> dict[str, Any]:
        """Parse JSON parameters."""
        if self.parameters_json:
            return json.loads(self.parameters_json)
        return {}

    @parameters.setter
    def parameters(self, value: dict[str, Any]) -> None:
        """Set JSON parameters."""
        self.parameters_json = json.dumps(value)


class Position(BaseModel):
    """Active or historical position model."""

    __tablename__ = "positions"

    portfolio_id: Mapped[str] = mapped_column(String(36), ForeignKey("portfolios.id", ondelete="CASCADE"), nullable=False)
    symbol: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    side: Mapped[str] = mapped_column(String(10), default="LONG", nullable=False)
    quantity: Mapped[Decimal] = mapped_column(Numeric(20, 8), nullable=False)
    average_entry_price: Mapped[Decimal] = mapped_column(Numeric(20, 8), nullable=False)
    current_price: Mapped[Decimal] = mapped_column(Numeric(20, 8), nullable=False)
    realized_pnl: Mapped[Decimal] = mapped_column(Numeric(20, 8), default=Decimal("0.0"), nullable=False)

    portfolio: Mapped[Portfolio] = relationship("Portfolio", back_populates="positions")

    __table_args__ = (
        UniqueConstraint("portfolio_id", "symbol", name="uq_portfolio_symbol"),
    )


class Order(BaseModel):
    """Trading order entity model."""

    __tablename__ = "orders"

    portfolio_id: Mapped[str] = mapped_column(String(36), ForeignKey("portfolios.id", ondelete="CASCADE"), nullable=False)
    strategy_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("strategies.id", ondelete="SET NULL"), nullable=True)
    symbol: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    side: Mapped[str] = mapped_column(String(10), nullable=False)
    order_type: Mapped[str] = mapped_column(String(20), nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="PENDING", nullable=False, index=True)
    quantity: Mapped[Decimal] = mapped_column(Numeric(20, 8), nullable=False)
    filled_quantity: Mapped[Decimal] = mapped_column(Numeric(20, 8), default=Decimal("0"), nullable=False)
    price: Mapped[Optional[Decimal]] = mapped_column(Numeric(20, 8), nullable=True)
    stop_price: Mapped[Optional[Decimal]] = mapped_column(Numeric(20, 8), nullable=True)
    average_fill_price: Mapped[Decimal] = mapped_column(Numeric(20, 8), default=Decimal("0"), nullable=False)
    commission_paid: Mapped[Decimal] = mapped_column(Numeric(20, 8), default=Decimal("0"), nullable=False)
    time_in_force: Mapped[str] = mapped_column(String(10), default="GTC", nullable=False)

    portfolio: Mapped[Portfolio] = relationship("Portfolio", back_populates="orders")
    strategy: Mapped[Optional[Strategy]] = relationship("Strategy", back_populates="orders")
    trades: Mapped[List[Trade]] = relationship("Trade", back_populates="order", cascade="all, delete-orphan")


class Trade(BaseModel):
    """Trade execution fill model."""

    __tablename__ = "trades"

    order_id: Mapped[str] = mapped_column(String(36), ForeignKey("orders.id", ondelete="CASCADE"), nullable=False)
    portfolio_id: Mapped[str] = mapped_column(String(36), ForeignKey("portfolios.id", ondelete="CASCADE"), nullable=False)
    symbol: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    side: Mapped[str] = mapped_column(String(10), nullable=False)
    quantity: Mapped[Decimal] = mapped_column(Numeric(20, 8), nullable=False)
    price: Mapped[Decimal] = mapped_column(Numeric(20, 8), nullable=False)
    commission: Mapped[Decimal] = mapped_column(Numeric(20, 8), default=Decimal("0"), nullable=False)
    realized_pnl: Mapped[Optional[Decimal]] = mapped_column(Numeric(20, 8), nullable=True)
    executed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)

    order: Mapped[Order] = relationship("Order", back_populates="trades")
    portfolio: Mapped[Portfolio] = relationship("Portfolio", back_populates="trades")


class Signal(BaseModel):
    """Quantitative trading signal model."""

    __tablename__ = "signals"

    strategy_id: Mapped[str] = mapped_column(String(36), ForeignKey("strategies.id", ondelete="CASCADE"), nullable=False)
    creator_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    symbol: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    direction: Mapped[str] = mapped_column(String(10), nullable=False)
    strength: Mapped[str] = mapped_column(String(20), default="MODERATE", nullable=False)
    target_weight: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 4), nullable=True)
    price: Mapped[Optional[Decimal]] = mapped_column(Numeric(20, 8), nullable=True)
    expiration: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    strategy: Mapped[Strategy] = relationship("Strategy", back_populates="signals")
    creator: Mapped[Optional[User]] = relationship("User", back_populates="created_signals")


class MarketData(BaseModel):
    """Historical OHLCV market data model."""

    __tablename__ = "market_data"

    symbol: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    interval: Mapped[str] = mapped_column(String(10), default="1d", nullable=False)
    open: Mapped[Decimal] = mapped_column(Numeric(20, 8), nullable=False)
    high: Mapped[Decimal] = mapped_column(Numeric(20, 8), nullable=False)
    low: Mapped[Decimal] = mapped_column(Numeric(20, 8), nullable=False)
    close: Mapped[Decimal] = mapped_column(Numeric(20, 8), nullable=False)
    volume: Mapped[Decimal] = mapped_column(Numeric(20, 4), nullable=False)

    __table_args__ = (
        UniqueConstraint("symbol", "timestamp", "interval", name="uq_symbol_time_interval"),
        Index("ix_market_data_lookup", "symbol", "interval", "timestamp"),
    )


from alphaquant.infrastructure.persistence.database.market_data_models import (
    BacktestResult,
    FeatureDataset,
    MarketCandle,
    MarketStructure,
    TechnicalIndicator,
)

__all__ = [
    "User",
    "Account",
    "Portfolio",
    "Symbol",
    "Strategy",
    "Position",
    "Order",
    "Trade",
    "Signal",
    "MarketData",
    "MarketCandle",
    "TechnicalIndicator",
    "MarketStructure",
    "FeatureDataset",
    "BacktestResult",
]