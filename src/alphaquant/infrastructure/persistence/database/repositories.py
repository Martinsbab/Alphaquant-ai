"""
AlphaQuant AI - Repository Layer

Repository pattern implementations providing type-safe data access
for all domain models with common CRUD operations and specialized queries.
Fully compatible with SQLite and PostgreSQL.
"""

from __future__ import annotations

from abc import ABC
from datetime import datetime
from decimal import Decimal
from typing import Any, Generic, List, Optional, Sequence, TypeVar

from sqlalchemy import desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from alphaquant.infrastructure.persistence.database.base import BaseModel, SoftDeleteMixin, TimestampMixin
from alphaquant.infrastructure.persistence.database.models import (
    Account,
    MarketData,
    Order,
    Portfolio,
    Position,
    Signal,
    Strategy,
    Symbol,
    Trade,
    User,
)

T = TypeVar("T", bound=BaseModel)


class Repository(Generic[T], ABC):
    """
    Abstract generic async repository providing common CRUD operations.
    """

    def __init__(self, session: AsyncSession, model_class: type[T]) -> None:
        self._session = session
        self._model_class = model_class

    @property
    def session(self) -> AsyncSession:
        """Get database session."""
        return self._session

    @property
    def model_class(self) -> type[T]:
        """Get model class."""
        return self._model_class

    async def get(self, id: str) -> Optional[T]:
        """Get entity by ID string."""
        return await self._session.get(self._model_class, id)

    async def get_or_raise(self, id: str) -> T:
        """Get entity by ID or raise ValueError."""
        entity = await self.get(id)
        if entity is None:
            raise ValueError(f"{self._model_class.__name__} not found: {id}")
        return entity

    async def list(
        self,
        *,
        limit: int = 100,
        offset: int = 0,
        order_by: Optional[str] = None,
        **filters: Any,
    ) -> Sequence[T]:
        """List entities with optional filters and pagination."""
        stmt = select(self._model_class)

        for key, value in filters.items():
            if hasattr(self._model_class, key):
                stmt = stmt.where(getattr(self._model_class, key) == value)

        if issubclass(self._model_class, SoftDeleteMixin):
            stmt = stmt.where(self._model_class.deleted_at.is_(None))

        if order_by:
            column = getattr(self._model_class, order_by, None)
            if column is not None:
                stmt = stmt.order_by(desc(column))
        elif issubclass(self._model_class, TimestampMixin):
            stmt = stmt.order_by(desc(self._model_class.created_at))

        stmt = stmt.limit(limit).offset(offset)
        result = await self._session.execute(stmt)
        return result.scalars().all()

    async def count(self, **filters: Any) -> int:
        """Count entities matching filters."""
        stmt = select(func.count()).select_from(self._model_class)

        for key, value in filters.items():
            if hasattr(self._model_class, key):
                stmt = stmt.where(getattr(self._model_class, key) == value)

        if issubclass(self._model_class, SoftDeleteMixin):
            stmt = stmt.where(self._model_class.deleted_at.is_(None))

        result = await self._session.execute(stmt)
        return result.scalar() or 0

    async def create(self, **kwargs: Any) -> T:
        """Create and flush new entity."""
        entity = self._model_class(**kwargs)
        self._session.add(entity)
        await self._session.flush()
        await self._session.refresh(entity)
        return entity

    async def update(self, id: str, **kwargs: Any) -> Optional[T]:
        """Update entity fields by ID."""
        entity = await self.get(id)
        if entity is None:
            return None

        for key, value in kwargs.items():
            if hasattr(entity, key):
                setattr(entity, key, value)

        await self._session.flush()
        await self._session.refresh(entity)
        return entity

    async def delete(self, id: str, soft: bool = True) -> bool:
        """Delete entity by ID."""
        entity = await self.get(id)
        if entity is None:
            return False

        if soft and isinstance(entity, SoftDeleteMixin):
            entity.soft_delete()
            await self._session.flush()
        else:
            await self._session.delete(entity)
            await self._session.flush()

        return True


class UserRepository(Repository[User]):
    """User repository for authentication and profile management."""

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session, User)

    async def get_by_email(self, email: str) -> Optional[User]:
        """Get user by email."""
        stmt = select(User).where(User.email == email.lower())
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_username(self, username: str) -> Optional[User]:
        """Get user by username."""
        stmt = select(User).where(User.username == username.lower())
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()


class PortfolioRepository(Repository[Portfolio]):
    """Portfolio repository."""

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session, Portfolio)

    async def get_by_owner(self, owner_id: str) -> Sequence[Portfolio]:
        """Get portfolios owned by user."""
        stmt = (
            select(Portfolio)
            .where(Portfolio.owner_id == owner_id, Portfolio.deleted_at.is_(None))
            .options(selectinload(Portfolio.positions))
        )
        result = await self.session.execute(stmt)
        return result.scalars().all()


class StrategyRepository(Repository[Strategy]):
    """Strategy repository."""

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session, Strategy)

    async def get_active_by_owner(self, owner_id: str) -> Sequence[Strategy]:
        """Get active strategies for user."""
        stmt = select(Strategy).where(Strategy.owner_id == owner_id, Strategy.is_active.is_(True))
        result = await self.session.execute(stmt)
        return result.scalars().all()


class PositionRepository(Repository[Position]):
    """Position repository."""

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session, Position)

    async def get_by_portfolio_and_symbol(self, portfolio_id: str, symbol: str) -> Optional[Position]:
        """Get position for symbol in portfolio."""
        stmt = select(Position).where(Position.portfolio_id == portfolio_id, Position.symbol == symbol)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def list_by_portfolio(self, portfolio_id: str) -> Sequence[Position]:
        """List active positions in portfolio."""
        stmt = select(Position).where(Position.portfolio_id == portfolio_id)
        result = await self.session.execute(stmt)
        return result.scalars().all()


class OrderRepository(Repository[Order]):
    """Order repository."""

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session, Order)

    async def list_active_by_portfolio(self, portfolio_id: str) -> Sequence[Order]:
        """List active (non-terminal) orders in portfolio."""
        stmt = select(Order).where(
            Order.portfolio_id == portfolio_id,
            Order.status.in_(["PENDING", "SUBMITTED", "PARTIALLY_FILLED"]),
        )
        result = await self.session.execute(stmt)
        return result.scalars().all()


class TradeRepository(Repository[Trade]):
    """Trade repository."""

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session, Trade)

    async def list_by_portfolio(self, portfolio_id: str, limit: int = 100) -> Sequence[Trade]:
        """List recent trades for portfolio."""
        stmt = (
            select(Trade)
            .where(Trade.portfolio_id == portfolio_id)
            .order_by(desc(Trade.executed_at))
            .limit(limit)
        )
        result = await self.session.execute(stmt)
        return result.scalars().all()


class SignalRepository(Repository[Signal]):
    """Signal repository."""

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session, Signal)

    async def list_recent_by_strategy(self, strategy_id: str, limit: int = 50) -> Sequence[Signal]:
        """List recent signals for strategy."""
        stmt = (
            select(Signal)
            .where(Signal.strategy_id == strategy_id)
            .order_by(desc(Signal.created_at))
            .limit(limit)
        )
        result = await self.session.execute(stmt)
        return result.scalars().all()


class MarketDataRepository(Repository[MarketData]):
    """MarketData repository."""

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session, MarketData)

    async def get_bars(
        self, symbol: str, interval: str = "1d", limit: int = 500
    ) -> Sequence[MarketData]:
        """Get OHLCV bars for symbol."""
        stmt = (
            select(MarketData)
            .where(MarketData.symbol == symbol, MarketData.interval == interval)
            .order_by(MarketData.timestamp.asc())
            .limit(limit)
        )
        result = await self.session.execute(stmt)
        return result.scalars().all()


class AccountRepository(Repository[Account]):
    """Account repository."""

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session, Account)


class SymbolRepository(Repository[Symbol]):
    """Symbol repository."""

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session, Symbol)

    async def get_by_ticker(self, ticker: str) -> Optional[Symbol]:
        """Get symbol by ticker."""
        stmt = select(Symbol).where(Symbol.ticker == ticker.upper())
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()


__all__ = [
    "Repository",
    "UserRepository",
    "PortfolioRepository",
    "StrategyRepository",
    "PositionRepository",
    "OrderRepository",
    "TradeRepository",
    "SignalRepository",
    "MarketDataRepository",
    "AccountRepository",
    "SymbolRepository",
]