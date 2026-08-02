"""
AlphaQuant AI - Database Manager

Singleton database connection manager with SQLAlchemy 2.x async engine,
connection pooling, and session management for SQLite and PostgreSQL.
"""

from __future__ import annotations

import asyncio
import logging
from contextlib import asynccontextmanager
from functools import lru_cache
from typing import AsyncGenerator, Optional

from sqlalchemy import event, text
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.pool import NullPool, QueuePool, StaticPool

from alphaquant.config import get_settings
from alphaquant.shared.kernel.exceptions import DatabaseError

logger = logging.getLogger(__name__)


class DatabaseManager:
    """
    Singleton database manager handling engine lifecycle, connection pooling,
    and session management.

    Features:
    - Singleton pattern ensuring a single engine per process
    - Full SQLite support (sqlite+aiosqlite) with foreign key pragma enforcement
    - QueuePool for PostgreSQL and NullPool / StaticPool for SQLite
    - Context-managed async sessions with automatic commit/rollback
    - Health check and graceful disposal
    """

    _instance: Optional[DatabaseManager] = None

    def __new__(cls) -> DatabaseManager:
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self) -> None:
        if self._initialized:
            return

        self._engine: Optional[AsyncEngine] = None
        self._session_factory: Optional[async_sessionmaker[AsyncSession]] = None
        self._settings = get_settings()
        self._initialized = True
        logger.info("DatabaseManager singleton initialized")

    @property
    def engine(self) -> AsyncEngine:
        """Get the async engine, initializing if necessary."""
        if self._engine is None:
            self.initialize()
        assert self._engine is not None
        return self._engine

    @property
    def session_factory(self) -> async_sessionmaker[AsyncSession]:
        """Get the session factory, initializing if necessary."""
        if self._session_factory is None:
            self.initialize()
        assert self._session_factory is not None
        return self._session_factory

    def initialize(self, database_url: Optional[str] = None, *, create_tables: bool = False) -> None:
        """
        Initialize the database engine and session factory.

        Args:
            database_url: Optional database connection URL (defaults to Settings).
            create_tables: If True, create tables synchronously/asynchronously.

        Raises:
            DatabaseError: If engine creation fails.
        """
        if self._engine is not None:
            return

        try:
            url = database_url or getattr(self._settings.database, "url", "sqlite+aiosqlite:///alphaquant.db")
            if url.startswith("sqlite://") and not url.startswith("sqlite+aiosqlite://"):
                url = url.replace("sqlite://", "sqlite+aiosqlite://")

            self._engine = self._create_engine(url)
            self._session_factory = async_sessionmaker(
                bind=self._engine,
                class_=AsyncSession,
                expire_on_commit=False,
                autoflush=True,
                autocommit=False,
            )

            logger.info("DatabaseManager initialized successfully with URL: %s", self._mask_url(url))

        except Exception as e:
            logger.error("Failed to initialize database: %s", str(e))
            raise DatabaseError(f"Database initialization failed: {e}") from e

    def _create_engine(self, url: str) -> AsyncEngine:
        """
        Create async engine configured for SQLite or PostgreSQL.

        For SQLite: Configures foreign keys pragma and thread safety.
        For PostgreSQL: QueuePool with pre-ping validation.
        """
        is_sqlite = "sqlite" in url

        if is_sqlite:
            connect_args = {"check_same_thread": False}
            pool_class = StaticPool if ":memory:" in url else NullPool

            engine = create_async_engine(
                url,
                poolclass=pool_class,
                echo=getattr(self._settings.database, "echo", False),
                connect_args=connect_args,
            )

            @event.listens_for(engine.sync_engine, "connect")
            def set_sqlite_pragma(dbapi_connection, connection_record):
                cursor = dbapi_connection.cursor()
                cursor.execute("PRAGMA foreign_keys=ON")
                cursor.close()

        else:
            engine = create_async_engine(
                url,
                poolclass=QueuePool,
                pool_size=getattr(self._settings.database, "pool_size", 10),
                max_overflow=getattr(self._settings.database, "max_overflow", 20),
                pool_timeout=getattr(self._settings.database, "pool_timeout", 30),
                pool_recycle=getattr(self._settings.database, "pool_recycle", 1800),
                pool_pre_ping=True,
                echo=getattr(self._settings.database, "echo", False),
            )

        return engine

    @asynccontextmanager
    async def session(self) -> AsyncGenerator[AsyncSession, None]:
        """
        Transactional async session context manager.

        Yields:
            AsyncSession: Transactional database session.
        """
        factory = self.session_factory
        session: AsyncSession = factory()
        try:
            yield session
            await session.commit()
        except Exception as e:
            await session.rollback()
            logger.error("Database session exception rolled back: %s", str(e))
            raise
        finally:
            await session.close()

    async def health_check(self) -> bool:
        """
        Perform a connection health check.

        Returns:
            True if database is responsive, False otherwise.
        """
        try:
            async with self.session() as session:
                result = await session.execute(text("SELECT 1"))
                return result.scalar() == 1
        except Exception as e:
            logger.error("Database health check failed: %s", str(e))
            return False

    async def close(self) -> None:
        """Close database engine and dispose of connections."""
        if self._engine is not None:
            await self._engine.dispose()
            self._engine = None
            self._session_factory = None
            logger.info("DatabaseManager closed")

    def _mask_url(self, url: str) -> str:
        """Mask credentials in database URL."""
        if "@" in url:
            parts = url.split("@")
            return f"****@{parts[-1]}"
        return url


@lru_cache(maxsize=1)
def get_database_manager() -> DatabaseManager:
    """
    Get the singleton database manager instance.

    Returns:
        DatabaseManager: Singleton instance.
    """
    return DatabaseManager()


async def close_database_manager() -> None:
    """Close singleton database manager."""
    manager = get_database_manager()
    await manager.close()
    DatabaseManager._instance = None