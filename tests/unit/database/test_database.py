"""
Unit tests for AlphaQuant AI database package, declarative models, and repository pattern.
"""

from decimal import Decimal
import pytest
import pytest_asyncio

from alphaquant.infrastructure.persistence.database import (
    Base,
    DatabaseManager,
    OrderRepository,
    PortfolioRepository,
    PositionRepository,
    SignalRepository,
    StrategyRepository,
    SymbolRepository,
    TradeRepository,
    UserRepository,
    get_database_manager,
    close_database_manager,
)


@pytest_asyncio.fixture(autouse=True)
async def reset_database_singleton():
    """Reset DatabaseManager singleton before and after each test."""
    await close_database_manager()
    yield
    await close_database_manager()


@pytest.mark.asyncio(loop_scope="function")
class TestDatabasePackage:
    """Comprehensive unit tests for database manager and repositories."""

    async def test_singleton_database_manager(self) -> None:
        db1 = get_database_manager()
        db2 = get_database_manager()
        assert db1 is db2

    async def test_database_lifecycle_and_repositories(self) -> None:
        db = DatabaseManager()
        db.initialize("sqlite+aiosqlite:///:memory:")

        # Create all tables on SQLite in-memory engine
        async with db.engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

        async with db.session() as session:
            user_repo = UserRepository(session)
            user = await user_repo.create(
                email="trader@alphaquant.ai",
                username="trader_one",
                hashed_password="hashed_secure_password",
            )
            assert user.id is not None
            assert user.email == "trader@alphaquant.ai"

            # Portfolio Repository
            portfolio_repo = PortfolioRepository(session)
            portfolio = await portfolio_repo.create(
                name="Primary Growth Portfolio",
                owner_id=user.id,
                cash_balance=Decimal("250000.00"),
            )
            assert portfolio.id is not None
            assert portfolio.cash_balance == Decimal("250000.00")

            # Strategy Repository
            strategy_repo = StrategyRepository(session)
            strategy = await strategy_repo.create(
                name="Statistical Arbitrage",
                description="Pair trading statistical arbitrage strategy",
                owner_id=user.id,
            )
            assert strategy.id is not None

            # Position Repository
            position_repo = PositionRepository(session)
            position = await position_repo.create(
                portfolio_id=portfolio.id,
                symbol="NVDA",
                side="LONG",
                quantity=Decimal("100"),
                average_entry_price=Decimal("120.00"),
                current_price=Decimal("130.00"),
            )
            assert position.symbol == "NVDA"

            found_pos = await position_repo.get_by_portfolio_and_symbol(portfolio.id, "NVDA")
            assert found_pos is not None
            assert found_pos.quantity == Decimal("100")

            # Order Repository
            order_repo = OrderRepository(session)
            order = await order_repo.create(
                portfolio_id=portfolio.id,
                strategy_id=strategy.id,
                symbol="NVDA",
                side="BUY",
                order_type="LIMIT",
                status="FILLED",
                quantity=Decimal("100"),
                filled_quantity=Decimal("100"),
                price=Decimal("120.00"),
                average_fill_price=Decimal("120.00"),
            )
            assert order.id is not None

            # Trade Repository
            trade_repo = TradeRepository(session)
            trade = await trade_repo.create(
                order_id=order.id,
                portfolio_id=portfolio.id,
                symbol="NVDA",
                side="BUY",
                quantity=Decimal("100"),
                price=Decimal("120.00"),
                commission=Decimal("2.00"),
            )
            assert trade.id is not None

            # Signal Repository
            signal_repo = SignalRepository(session)
            signal = await signal_repo.create(
                strategy_id=strategy.id,
                creator_id=user.id,
                symbol="NVDA",
                direction="LONG",
                strength="STRONG",
                target_weight=Decimal("0.15"),
            )
            assert signal.id is not None

            # Symbol Repository
            symbol_repo = SymbolRepository(session)
            sym_entity = await symbol_repo.create(
                ticker="NVDA",
                name="NVIDIA Corporation",
                asset_class="EQUITY",
                exchange="NASDAQ",
            )
            assert sym_entity.ticker == "NVDA"
