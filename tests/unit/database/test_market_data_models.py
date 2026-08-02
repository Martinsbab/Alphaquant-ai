"""
Unit tests for Market Data declarative ORM models.
"""

from datetime import datetime, timezone
from decimal import Decimal
import pytest
import pytest_asyncio

from alphaquant.infrastructure.persistence.database import (
    BacktestResult,
    Base,
    DatabaseManager,
    FeatureDataset,
    MarketCandle,
    MarketStructure,
    PortfolioRepository,
    StrategyRepository,
    TechnicalIndicator,
    TradeRepository,
    UserRepository,
    close_database_manager,
    get_database_manager,
)


@pytest_asyncio.fixture(autouse=True)
async def reset_database_singleton():
    await close_database_manager()
    yield
    await close_database_manager()


@pytest.mark.asyncio(loop_scope="function")
class TestMarketDataModels:
    """Test suite verifying market data models, relationships, and validation."""

    async def test_market_candle_creation_and_validation(self) -> None:
        db = get_database_manager()
        db.initialize("sqlite+aiosqlite:///:memory:")

        async with db.engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

        async with db.session() as session:
            candle = MarketCandle(
                symbol="AAPL",
                exchange="NASDAQ",
                interval="1d",
                timestamp=datetime.now(timezone.utc),
                open=Decimal("180.00"),
                high=Decimal("185.00"),
                low=Decimal("179.50"),
                close=Decimal("184.20"),
                volume=Decimal("5000000.0"),
            )
            session.add(candle)
            await session.flush()
            assert candle.id is not None
            assert candle.symbol == "AAPL"

            # Validate invalid price exception
            with pytest.raises(ValueError, match="strictly positive"):
                MarketCandle(
                    symbol="AAPL",
                    interval="1d",
                    timestamp=datetime.now(timezone.utc),
                    open=Decimal("-10.0"),
                    high=Decimal("185.00"),
                    low=Decimal("179.50"),
                    close=Decimal("184.20"),
                    volume=Decimal("100"),
                )

        await db.close()

    async def test_technical_indicator_relationship(self) -> None:
        db = get_database_manager()
        db.initialize("sqlite+aiosqlite:///:memory:")

        async with db.engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

        async with db.session() as session:
            candle = MarketCandle(
                symbol="MSFT",
                interval="1h",
                timestamp=datetime.now(timezone.utc),
                open=Decimal("400.00"),
                high=Decimal("405.00"),
                low=Decimal("399.00"),
                close=Decimal("404.00"),
                volume=Decimal("1200000.0"),
            )
            session.add(candle)
            await session.flush()

            indicator = TechnicalIndicator(
                candle_id=candle.id,
                symbol="MSFT",
                interval="1h",
                timestamp=candle.timestamp,
                indicator_name="RSI_14",
                value=Decimal("65.45"),
            )
            indicator.parameters = {"period": 14}
            session.add(indicator)
            await session.flush()

            assert indicator.id is not None
            assert indicator.parameters == {"period": 14}
            assert indicator.candle_id == candle.id

        await db.close()

    async def test_market_structure_and_feature_dataset(self) -> None:
        db = get_database_manager()
        db.initialize("sqlite+aiosqlite:///:memory:")

        async with db.engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

        async with db.session() as session:
            structure = MarketStructure(
                symbol="BTCUSD",
                interval="15m",
                timestamp=datetime.now(timezone.utc),
                structure_type="ORDER_BLOCK_BULL",
                price_level=Decimal("65000.00"),
                upper_bound=Decimal("65200.00"),
                lower_bound=Decimal("64800.00"),
                is_active=True,
            )
            session.add(structure)

            dataset = FeatureDataset(
                name="momentum_features_v1",
                symbol="BTCUSD",
                timeframe="15m",
                start_time=datetime.now(timezone.utc),
                end_time=datetime.now(timezone.utc),
                rows_count=1000,
                cols_count=25,
                version="1.0.0",
                feature_names=["rsi", "macd", "sma_50", "sma_200"],
            )
            session.add(dataset)
            await session.flush()

            assert structure.id is not None
            assert dataset.id is not None
            assert dataset.feature_names == ["rsi", "macd", "sma_50", "sma_200"]

        await db.close()

    async def test_backtest_result_and_strategy(self) -> None:
        db = get_database_manager()
        db.initialize("sqlite+aiosqlite:///:memory:")

        async with db.engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

        async with db.session() as session:
            user = await UserRepository(session).create(
                email="quant_bt@alphaquant.ai",
                username="quant_bt",
                hashed_password="hashed_secure_password",
            )

            strategy = await StrategyRepository(session).create(
                name="Trend Following Momentum",
                description="CTA style trend following momentum",
                owner_id=user.id,
            )

            backtest = BacktestResult(
                strategy_id=strategy.id,
                run_name="Run_2026_Q1",
                start_date=datetime.now(timezone.utc),
                end_date=datetime.now(timezone.utc),
                initial_capital=Decimal("1000000.00"),
                final_equity=Decimal("1350000.00"),
                total_return=Decimal("0.35"),
                sharpe_ratio=Decimal("2.15"),
                max_drawdown=Decimal("-0.08"),
                total_trades=42,
            )
            session.add(backtest)
            await session.flush()

            assert backtest.id is not None
            assert backtest.strategy_id == strategy.id
            assert backtest.total_return == Decimal("0.35")

        await db.close()
