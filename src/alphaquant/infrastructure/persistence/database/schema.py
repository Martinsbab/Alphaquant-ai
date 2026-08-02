"""
AlphaQuant AI - Database Schema

Pydantic validation schemas for API request/response models and
DDL utilities for database initialization and migration.
"""

from __future__ import annotations

import re
from datetime import datetime
from decimal import Decimal
from typing import Any, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator
from pydantic.types import UUID4

# --- Pydantic Models for Validation ---

class UserBase(BaseModel):
    """Base user schema with common fields."""
    email: str = Field(..., min_length=3, max_length=255, description="User email")
    username: str = Field(..., min_length=3, max_length=100, description="Username")
    full_name: Optional[str] = Field(None, max_length=255, description="Full name")
    timezone: str = Field(default="UTC", description="User timezone")

    @field_validator("email")
    @classmethod
    def validate_email(cls, v: str) -> str:
        if not re.match(r"^[^@]+@[^@]+\.[^@]+$", v):
            raise ValueError("Invalid email format")
        return v.lower()

    @field_validator("username")
    @classmethod
    def validate_username(cls, v: str) -> str:
        if not re.match(r"^[a-zA-Z0-9_-]+$", v):
            raise ValueError("Username must contain only letters, numbers, underscore, hyphen")
        return v.lower()


class UserCreate(UserBase):
    """Schema for creating a new user."""
    password: str = Field(..., min_length=12, max_length=128, description="Password")

    @field_validator("password")
    @classmethod
    def validate_password(cls, v: str) -> str:
        # Check for uppercase, lowercase, digit, symbol
        if not re.search(r"[A-Z]", v):
            raise ValueError("Password must contain at least one uppercase letter")
        if not re.search(r"[a-z]", v):
            raise ValueError("Password must contain at least one lowercase letter")
        if not re.search(r"\d", v):
            raise ValueError("Password must contain at least one digit")
        if not re.search(r"[!@#$%^&*(),.?\":{}|<>]", v):
            raise ValueError("Password must contain at least one special character")
        return v


class UserUpdate(BaseModel):
    """Schema for updating a user."""
    email: Optional[str] = Field(None, min_length=3, max_length=255)
    full_name: Optional[str] = Field(None, max_length=255)
    timezone: Optional[str] = Field(None)
    is_active: Optional[bool] = None
    is_verified: Optional[bool] = None


class UserResponse(UserBase):
    """Schema for user response."""
    model_config = ConfigDict(from_attributes=True)

    id: StrUUID
    is_active: bool
    is_superuser: bool
    is_verified: bool
    created_at: datetime
    updated_at: datetime
    last_login: Optional[datetime] = None


# --- Portfolio Schemas ---

class PortfolioBase(BaseModel):
    """Base portfolio schema."""
    name: str = Field(..., min_length=1, max_length=255, description="Portfolio name")
    description: Optional[str] = Field(None, description="Description")
    base_currency: str = Field(default="USD", min_length=3, max_length=3, description="Base currency (ISO 4217)")
    initial_capital: Decimal = Field(default=Decimal("0"), ge=0, description="Initial capital")
    max_leverage: Decimal = Field(default=Decimal("1.0"), ge=Decimal("1.0"), le=Decimal("10.0"))
    risk_limit: Optional[Decimal] = Field(None, ge=0, le=1, description="Risk limit (VaR)")
    is_paper_trading: bool = Field(default=True)

    @field_validator("base_currency")
    @classmethod
    def validate_currency(cls, v: str) -> str:
        return v.upper()


class PortfolioCreate(PortfolioBase):
    """Schema for creating a portfolio."""
    pass


class PortfolioUpdate(BaseModel):
    """Schema for updating a portfolio."""
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = None
    base_currency: Optional[str] = Field(None, min_length=3, max_length=3)
    max_leverage: Optional[Decimal] = Field(None, ge=Decimal("1.0"), le=Decimal("10.0"))
    risk_limit: Optional[Decimal] = Field(None, ge=0, le=1)
    is_active: Optional[bool] = None
    is_paper_trading: Optional[bool] = None


class PortfolioResponse(PortfolioBase):
    """Schema for portfolio response."""
    model_config = ConfigDict(from_attributes=True)

    id: StrUUID
    owner_id: StrUUID
    current_value: Decimal
    cash_balance: Decimal
    is_active: bool
    created_at: datetime
    updated_at: datetime
    deleted_at: Optional[datetime] = None


# --- Strategy Schemas ---

class StrategyBase(BaseModel):
    """Base strategy schema."""
    name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    strategy_type: str = Field(default="custom", description="Strategy category")
    parameters: dict = Field(default_factory=dict)
    universe: list[str] = Field(default_factory=list)
    max_position_size: Decimal = Field(default=Decimal("0.1"), gt=0, le=1)
    max_sector_exposure: Decimal = Field(default=Decimal("0.3"), gt=0, le=1)
    stop_loss_pct: Optional[Decimal] = Field(None, gt=0, le=1)
    take_profit_pct: Optional[Decimal] = Field(None, gt=0, le=10)
    tags: list[str] = Field(default_factory=list)

    @field_validator("universe")
    @classmethod
    def validate_universe(cls, v: list[str]) -> list[str]:
        return [s.upper().strip() for s in v if s.strip()]


class StrategyCreate(StrategyBase):
    """Schema for creating a strategy."""
    portfolio_id: Optional[StrUUID] = None


class StrategyUpdate(BaseModel):
    """Schema for updating a strategy."""
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = None
    status: Optional[str] = None
    parameters: Optional[dict] = None
    universe: Optional[list[str]] = None
    max_position_size: Optional[Decimal] = Field(None, gt=0, le=1)
    max_sector_exposure: Optional[Decimal] = Field(None, gt=0, le=1)
    stop_loss_pct: Optional[Decimal] = Field(None, gt=0, le=1)
    take_profit_pct: Optional[Decimal] = Field(None, gt=0, le=10)
    tags: Optional[list[str]] = None
    portfolio_id: Optional[StrUUID] = None


class StrategyResponse(StrategyBase):
    """Schema for strategy response."""
    model_config = ConfigDict(from_attributes=True)

    id: StrUUID
    owner_id: StrUUID
    portfolio_id: Optional[StrUUID] = None
    status: str
    total_return: Decimal
    sharpe_ratio: Optional[Decimal] = None
    max_drawdown: Optional[Decimal] = None
    win_rate: Optional[Decimal] = None
    total_trades: int
    version: str
    created_at: datetime
    updated_at: datetime
    deleted_at: Optional[datetime] = None


# --- Trade Schemas ---

class TradeBase(BaseModel):
    """Base trade schema."""
    symbol: str = Field(..., min_length=1, max_length=20)
    exchange: str = Field(default="NASDAQ", max_length=50)
    side: str = Field(..., pattern="^(buy|sell|BUY|SELL)$")
    quantity: Decimal = Field(..., gt=0)
    price: Decimal = Field(..., gt=0)
    commission: Decimal = Field(default=Decimal("0"), ge=0)
    slippage: Decimal = Field(default=Decimal("0"), ge=0)
    trade_metadata: dict = Field(default_factory=dict)

    @field_validator("symbol")
    @classmethod
    def validate_symbol(cls, v: str) -> str:
        return v.upper().strip()


class TradeCreate(TradeBase):
    """Schema for creating a trade."""
    portfolio_id: StrUUID
    strategy_id: Optional[StrUUID] = None
    order_id: Optional[StrUUID] = None
    executed_at: datetime
    settlement_date: Optional[datetime] = None


class TradeResponse(TradeBase):
    """Schema for trade response."""
    model_config = ConfigDict(from_attributes=True)

    id: StrUUID
    portfolio_id: StrUUID
    strategy_id: Optional[StrUUID] = None
    order_id: Optional[StrUUID] = None
    trade_value: Decimal
    executed_at: datetime
    settlement_date: Optional[datetime] = None
    created_at: datetime


# --- Position Schemas ---

class PositionBase(BaseModel):
    """Base position schema."""
    symbol: str = Field(..., min_length=1, max_length=20)
    exchange: str = Field(default="NASDAQ", max_length=50)
    side: str = Field(default="long", pattern="^(long|short|LONG|SHORT)$")

    @field_validator("symbol")
    @classmethod
    def validate_symbol(cls, v: str) -> str:
        return v.upper().strip()


class PositionCreate(PositionBase):
    """Schema for creating a position."""
    portfolio_id: StrUUID
    strategy_id: Optional[StrUUID] = None
    quantity: Decimal = Field(..., ge=0)
    avg_entry_price: Decimal = Field(..., ge=0)
    current_price: Optional[Decimal] = Field(None, ge=0)


class PositionUpdate(BaseModel):
    """Schema for updating a position."""
    quantity: Optional[Decimal] = Field(None, ge=0)
    avg_entry_price: Optional[Decimal] = Field(None, ge=0)
    current_price: Optional[Decimal] = Field(None, ge=0)
    is_open: Optional[bool] = None
    closed_at: Optional[datetime] = None


class PositionResponse(PositionBase):
    """Schema for position response."""
    model_config = ConfigDict(from_attributes=True)

    id: StrUUID
    portfolio_id: StrUUID
    strategy_id: Optional[StrUUID] = None
    quantity: Decimal
    avg_entry_price: Decimal
    current_price: Optional[Decimal] = None
    market_value: Decimal
    unrealized_pnl: Decimal
    realized_pnl: Decimal
    is_open: bool
    opened_at: datetime
    closed_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime


# --- Market Data Schemas ---

class MarketDataBase(BaseModel):
    """Base market data schema."""
    symbol: str = Field(..., min_length=1, max_length=20)
    exchange: str = Field(default="NASDAQ", max_length=50)
    timeframe: str = Field(..., pattern=r"^(1m|5m|15m|30m|1h|4h|1d|1w|1M)$")
    timestamp: datetime
    open_price: Decimal = Field(..., gt=0)
    high_price: Decimal = Field(..., gt=0)
    low_price: Decimal = Field(..., gt=0)
    close_price: Decimal = Field(..., gt=0)
    volume: Decimal = Field(default=Decimal("0"), ge=0)
    vwap: Optional[Decimal] = Field(None, gt=0)
    trade_count: Optional[int] = Field(None, ge=0)

    @field_validator("symbol")
    @classmethod
    def validate_symbol(cls, v: str) -> str:
        return v.upper().strip()

    @model_validator(mode="after")
    def validate_ohlc(self) -> "MarketDataBase":
        if not (self.low_price <= self.open_price <= self.high_price):
            raise ValueError("Open price must be between low and high")
        if not (self.low_price <= self.close_price <= self.high_price):
            raise ValueError("Close price must be between low and high")
        return self


class MarketDataCreate(MarketDataBase):
    """Schema for creating market data."""
    source: str = Field(default="yfinance", max_length=50)
    is_adjusted: bool = False


class MarketDataResponse(MarketDataBase):
    """Schema for market data response."""
    model_config = ConfigDict(from_attributes=True)

    id: StrUUID
    open_interest: Optional[Decimal] = None
    funding_rate: Optional[Decimal] = None
    source: str
    is_adjusted: bool
    created_at: datetime


# --- Signal Schemas ---

class SignalBase(BaseModel):
    """Base signal schema."""
    symbol: str = Field(..., min_length=1, max_length=20)
    signal_type: str = Field(..., pattern="^(buy|sell|hold|close_long|close_short)$")
    strength: str = Field(default="moderate", pattern="^(weak|moderate|strong|very_strong)$")
    confidence: Decimal = Field(default=Decimal("0.5"), ge=0, le=1)
    target_price: Optional[Decimal] = Field(None, gt=0)
    stop_loss: Optional[Decimal] = Field(None, gt=0)
    take_profit: Optional[Decimal] = Field(None, gt=0)
    suggested_quantity: Optional[Decimal] = Field(None, gt=0)
    reasoning: Optional[str] = None
    features: dict = Field(default_factory=dict)

    @field_validator("symbol")
    @classmethod
    def validate_symbol(cls, v: str) -> str:
        return v.upper().strip()


class SignalCreate(SignalBase):
    """Schema for creating a signal."""
    strategy_id: StrUUID
    expires_at: Optional[datetime] = None


class SignalResponse(SignalBase):
    """Schema for signal response."""
    model_config = ConfigDict(from_attributes=True)

    id: StrUUID
    strategy_id: StrUUID
    creator_id: Optional[StrUUID] = None
    generated_at: datetime
    expires_at: Optional[datetime] = None
    executed_at: Optional[datetime] = None
    executed_price: Optional[Decimal] = None
    is_executed: bool
    created_at: datetime
    updated_at: datetime
    deleted_at: Optional[datetime] = None


# --- Order Schemas ---

class OrderBase(BaseModel):
    """Base order schema."""
    symbol: str = Field(..., min_length=1, max_length=20)
    exchange: str = Field(default="NASDAQ", max_length=50)
    side: str = Field(..., pattern="^(buy|sell|BUY|SELL)$")
    order_type: str = Field(default="market", pattern="^(market|limit|stop|stop_limit|trailing_stop)$")
    quantity: Decimal = Field(..., gt=0)
    price: Optional[Decimal] = Field(None, gt=0)
    stop_price: Optional[Decimal] = Field(None, gt=0)
    trailing_amount: Optional[Decimal] = Field(None, gt=0)
    time_in_force: str = Field(default="day", pattern="^(day|gtc|ioc|fok|gtd)$")
    expires_at: Optional[datetime] = None
    metadata: dict = Field(default_factory=dict)

    @field_validator("symbol")
    @classmethod
    def validate_symbol(cls, v: str) -> str:
        return v.upper().strip()

    @model_validator(mode="after")
    def validate_order_type_fields(self) -> "OrderBase":
        if self.order_type in ("limit", "stop_limit") and self.price is None:
            raise ValueError(f"Limit price required for {self.order_type} order")
        if self.order_type in ("stop", "stop_limit") and self.stop_price is None:
            raise ValueError(f"Stop price required for {self.order_type} order")
        if self.order_type == "trailing_stop" and self.trailing_amount is None:
            raise ValueError("Trailing amount required for trailing_stop order")
        if self.order_type == "stop_limit" and self.price <= self.stop_price:
            raise ValueError("Limit price must be greater than stop price for stop_limit orders")
        return self


class OrderCreate(OrderBase):
    """Schema for creating an order."""
    portfolio_id: StrUUID
    strategy_id: Optional[StrUUID] = None
    signal_id: Optional[StrUUID] = None
    account_id: Optional[StrUUID] = None
    client_order_id: Optional[str] = Field(None, max_length=100)


class OrderUpdate(BaseModel):
    """Schema for updating an order."""
    status: Optional[str] = None
    filled_quantity: Optional[Decimal] = Field(None, ge=0)
    avg_fill_price: Optional[Decimal] = Field(None, gt=0)
    commission: Optional[Decimal] = Field(None, ge=0)
    reject_reason: Optional[str] = None


class OrderResponse(OrderBase):
    """Schema for order response."""
    model_config = ConfigDict(from_attributes=True)

    id: StrUUID
    portfolio_id: StrUUID
    strategy_id: Optional[StrUUID] = None
    signal_id: Optional[StrUUID] = None
    account_id: Optional[StrUUID] = None
    broker_order_id: Optional[str] = None
    client_order_id: Optional[str] = None
    status: str
    filled_quantity: Decimal
    remaining_quantity: Decimal
    avg_fill_price: Optional[Decimal] = None
    commission: Decimal
    submitted_at: Optional[datetime] = None
    filled_at: Optional[datetime] = None
    cancelled_at: Optional[datetime] = None
    reject_reason: Optional[str] = None
    created_at: datetime
    updated_at: datetime


# --- Account Schemas ---

class AccountBase(BaseModel):
    """Base account schema."""
    name: str = Field(..., min_length=1, max_length=100)
    broker_type: str = Field(..., pattern="^(alpaca|ibkr|td_ameritrade|binance|custom)$")
    account_type: str = Field(default="paper", pattern="^(live|paper|simulation)$")
    broker_account_id: str = Field(..., min_length=1, max_length=100)

    @field_validator("broker_account_id")
    @classmethod
    def validate_broker_account_id(cls, v: str) -> str:
        return v.strip()


class AccountCreate(AccountBase):
    """Schema for creating an account."""
    api_key: str = Field(..., min_length=1, description="API key (will be encrypted)")
    api_secret: str = Field(..., min_length=1, description="API secret (will be encrypted)")
    base_url: Optional[str] = Field(None, max_length=255)
    is_default: bool = False


class AccountUpdate(BaseModel):
    """Schema for updating an account."""
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    is_active: Optional[bool] = None
    is_default: Optional[bool] = None
    base_url: Optional[str] = Field(None, max_length=255)


class AccountResponse(AccountBase):
    """Schema for account response."""
    model_config = ConfigDict(from_attributes=True)

    id: StrUUID
    owner_id: StrUUID
    portfolio_id: Optional[StrUUID] = None
    is_active: bool
    is_default: bool
    buying_power: Optional[Decimal] = None
    cash_balance: Optional[Decimal] = None
    portfolio_value: Optional[Decimal] = None
    last_sync: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime


# --- Symbol Schemas ---

class SymbolBase(BaseModel):
    """Base symbol schema."""
    symbol: str = Field(..., min_length=1, max_length=20)
    name: str = Field(..., min_length=1, max_length=255)
    exchange: str = Field(default="NASDAQ", max_length=50)
    asset_class: str = Field(default="equity", pattern="^(equity|etf|option|future|crypto|forex|bond|commodity|index)$")
    sector: Optional[str] = Field(None, max_length=100)
    industry: Optional[str] = Field(None, max_length=100)
    currency: str = Field(default="USD", min_length=3, max_length=3)
    lot_size: int = Field(default=1, gt=0)
    tick_size: Decimal = Field(default=Decimal("0.01"), gt=0)
    is_tradable: bool = True

    @field_validator("symbol")
    @classmethod
    def validate_symbol(cls, v: str) -> str:
        return v.upper().strip()

    @field_validator("currency")
    @classmethod
    def validate_currency(cls, v: str) -> str:
        return v.upper()


class SymbolCreate(SymbolBase):
    """Schema for creating a symbol."""
    pass


class SymbolUpdate(BaseModel):
    """Schema for updating a symbol."""
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    exchange: Optional[str] = Field(None, max_length=50)
    asset_class: Optional[str] = None
    sector: Optional[str] = Field(None, max_length=100)
    industry: Optional[str] = Field(None, max_length=100)
    currency: Optional[str] = Field(None, min_length=3, max_length=3)
    lot_size: Optional[int] = Field(None, gt=0)
    tick_size: Optional[Decimal] = Field(None, gt=0)
    is_active: Optional[bool] = None
    is_tradable: Optional[bool] = None


class SymbolResponse(SymbolBase):
    """Schema for symbol response."""
    model_config = ConfigDict(from_attributes=True)

    id: StrUUID
    is_active: bool
    margin_requirement: Decimal
    created_at: datetime
    updated_at: datetime


# --- Pagination Schemas ---

class PaginationParams(BaseModel):
    """Pagination parameters."""
    page: int = Field(default=1, ge=1, description="Page number")
    page_size: int = Field(default=20, ge=1, le=100, description="Items per page")


class PaginatedResponse(BaseModel):
    """Generic paginated response."""
    model_config = ConfigDict(arbitrary_types_allowed=True)

    items: list[Any]
    total: int
    page: int
    page_size: int
    total_pages: int

    @property
    def has_next(self) -> bool:
        return self.page < self.total_pages

    @property
    def has_prev(self) -> bool:
        return self.page > 1


# --- DDL Utilities ---

async def create_all_tables(engine) -> None:
    """
    Create all database tables from metadata.

    Args:
        engine: AsyncEngine instance
    """
    from alphaquant.infrastructure.persistence.database.base import Base
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def drop_all_tables(engine) -> None:
    """
    Drop all database tables (use with caution).

    Args:
        engine: AsyncEngine instance
    """
    from alphaquant.infrastructure.persistence.database.base import Base
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


async def init_db(engine, create_tables: bool = True) -> None:
    """
    Initialize database - create tables if they don't exist.

    Args:
        engine: AsyncEngine instance
        create_tables: Whether to create tables
    """
    if create_tables:
        await create_all_tables(engine)

    # Verify connection
    async with engine.connect() as conn:
        await conn.execute("SELECT 1")


def get_table_names() -> list[str]:
    """
    Get all table names from metadata.

    Returns:
        List of table names
    """
    from alphaquant.infrastructure.persistence.database.base import Base
    return list(Base.metadata.tables.keys())


def get_foreign_keys() -> list[dict]:
    """
    Get all foreign key constraints.

    Returns:
        List of foreign key definitions
    """
    from alphaquant.infrastructure.persistence.database.base import Base
    fkeys = []
    for table in Base.metadata.tables.values():
        for fk in table.foreign_keys:
            fkeys.append({
                "table": table.name,
                "column": fk.parent.name,
                "references_table": fk.column.table.name,
                "references_column": fk.column.name,
                "ondelete": fk.ondelete,
            })
    return fkeys


def get_indexes() -> list[dict]:
    """
    Get all index definitions.

    Returns:
        List of index definitions
    """
    from alphaquant.infrastructure.persistence.database.base import Base
    indexes = []
    for table in Base.metadata.tables.values():
        for idx in table.indexes:
            indexes.append({
                "table": table.name,
                "name": idx.name,
                "columns": [c.name for c in idx.columns],
                "unique": idx.unique,
            })
    return indexes


# --- Migration Helpers ---

class MigrationHelper:
    """
    Helper class for database migrations.

    Provides utilities for common migration operations.
    """

    @staticmethod
    async def add_column(engine, table: str, column_name: str, column_type: str,
                         nullable: bool = True, default: str | None = None) -> None:
        """Add a column to a table."""
        sql = f"ALTER TABLE {table} ADD COLUMN {column_name} {column_type}"
        if not nullable:
            sql += " NOT NULL"
        if default:
            sql += f" DEFAULT {default}"
        async with engine.begin() as conn:
            await conn.execute(sql)

    @staticmethod
    async def drop_column(engine, table: str, column_name: str) -> None:
        """Drop a column from a table."""
        sql = f"ALTER TABLE {table} DROP COLUMN {column_name}"
        async with engine.begin() as conn:
            await conn.execute(sql)

    @staticmethod
    async def rename_column(engine, table: str, old_name: str, new_name: str) -> None:
        """Rename a column."""
        sql = f"ALTER TABLE {table} RENAME COLUMN {old_name} TO {new_name}"
        async with engine.begin() as conn:
            await conn.execute(sql)

    @staticmethod
    async def create_index(engine, table: str, columns: list[str],
                           name: str | None = None, unique: bool = False) -> None:
        """Create an index."""
        col_str = ", ".join(columns)
        idx_name = name or f"ix_{table}_{'_'.join(columns)}"
        unique_str = "UNIQUE " if unique else ""
        sql = f"CREATE {unique_str}INDEX {idx_name} ON {table} ({col_str})"
        async with engine.begin() as conn:
            await conn.execute(sql)

    @staticmethod
    async def drop_index(engine, index_name: str) -> None:
        """Drop an index."""
        sql = f"DROP INDEX IF EXISTS {index_name}"
        async with engine.begin() as conn:
            await conn.execute(sql)


# --- Validation Functions ---

def validate_uuid(value: str) -> str:
    """Validate and normalize UUID string."""
    try:
        UUID(value)
        return value
    except ValueError:
        raise ValueError(f"Invalid UUID: {value}")


def validate_symbol(symbol: str) -> str:
    """Validate trading symbol format."""
    if not re.match(r"^[A-Z0-9\.\-]+$", symbol.upper()):
        raise ValueError(f"Invalid symbol format: {symbol}")
    return symbol.upper()


def validate_timeframe(timeframe: str) -> str:
    """Validate timeframe string."""
    valid = {"1m", "5m", "15m", "30m", "1h", "4h", "1d", "1w", "1M"}
    if timeframe not in valid:
        raise ValueError(f"Invalid timeframe: {timeframe}. Valid: {valid}")
    return timeframe


def validate_decimal_precision(value: Decimal, max_digits: int = 18, decimal_places: int = 8) -> Decimal:
    """Validate decimal precision and scale."""
    if value is not None:
        tuple_repr = value.as_tuple()
        total_digits = len(tuple_repr.digits)
        if total_digits > max_digits:
            raise ValueError(f"Value exceeds maximum {max_digits} digits")
        if -tuple_repr.exponent > decimal_places:
            raise ValueError(f"Value exceeds maximum {decimal_places} decimal places")
    return value


# --- Export all schemas ---

__all__ = [
    # User schemas
    "UserBase", "UserCreate", "UserUpdate", "UserResponse",
    # Portfolio schemas
    "PortfolioBase", "PortfolioCreate", "PortfolioUpdate", "PortfolioResponse",
    # Strategy schemas
    "StrategyBase", "StrategyCreate", "StrategyUpdate", "StrategyResponse",
    # Trade schemas
    "TradeBase", "TradeCreate", "TradeResponse",
    # Position schemas
    "PositionBase", "PositionCreate", "PositionUpdate", "PositionResponse",
    # Market Data schemas
    "MarketDataBase", "MarketDataCreate", "MarketDataResponse",
    # Signal schemas
    "SignalBase", "SignalCreate", "SignalResponse",
    # Order schemas
    "OrderBase", "OrderCreate", "OrderUpdate", "OrderResponse",
    # Account schemas
    "AccountBase", "AccountCreate", "AccountUpdate", "AccountResponse",
    # Symbol schemas
    "SymbolBase", "SymbolCreate", "SymbolUpdate", "SymbolResponse",
    # Pagination
    "PaginationParams", "PaginatedResponse",
    # DDL utilities
    "create_all_tables", "drop_all_tables", "init_db", "get_table_names",
    "get_foreign_keys", "get_indexes", "MigrationHelper",
    # Validation
    "validate_uuid", "validate_symbol", "validate_timeframe", "validate_decimal_precision",
]