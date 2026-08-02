"""
Unit tests for FeatureEngine service, MarketStructureService, duplicate column resolution,
incremental updates, and SQLite database storage with dependency injection.
"""

from datetime import datetime, timezone
from decimal import Decimal
import numpy as np
import pandas as pd
import pytest
import pytest_asyncio

from alphaquant.domain.indicators.trend import EMA, SMA
from alphaquant.domain.services.feature_engine import FeatureEngine
from alphaquant.domain.services.market_structure_service import MarketStructureService
from alphaquant.infrastructure.persistence.database import (
    Base,
    DatabaseManager,
    FeatureDataset,
    close_database_manager,
    get_database_manager,
)


@pytest_asyncio.fixture(autouse=True)
async def reset_database_singleton():
    await close_database_manager()
    yield
    await close_database_manager()


@pytest.fixture
def sample_ohlcv_dataframe() -> pd.DataFrame:
    dates = pd.date_range("2026-08-01", periods=60, freq="1D")
    np.random.seed(42)
    close = 100.0 + np.cumsum(np.random.normal(0, 1, 60))
    high = close + np.random.uniform(0.5, 2.0, 60)
    low = close - np.random.uniform(0.5, 2.0, 60)
    open_p = close + np.random.uniform(-0.5, 0.5, 60)
    volume = np.random.uniform(1000, 5000, 60)

    return pd.DataFrame(
        {
            "open": open_p,
            "high": high,
            "low": low,
            "close": close,
            "volume": volume,
        },
        index=dates,
    )


class TestMarketStructureService:
    def test_market_structure_detection(self, sample_ohlcv_dataframe: pd.DataFrame) -> None:
        service = MarketStructureService(pivot_left=2, pivot_right=2)
        struct_df = service.compute_structure_features(sample_ohlcv_dataframe)

        assert isinstance(struct_df, pd.DataFrame)
        assert "is_swing_high" in struct_df.columns
        assert "is_swing_low" in struct_df.columns
        assert "fvg_bull" in struct_df.columns
        assert "fvg_bear" in struct_df.columns
        assert "ob_bull" in struct_df.columns
        assert "ob_bear" in struct_df.columns
        assert len(struct_df) == len(sample_ohlcv_dataframe)


class TestFeatureEngineSync:
    def test_deduplicate_columns(self) -> None:
        engine = FeatureEngine()
        df = pd.DataFrame([[1, 2, 3]], columns=["close", "close", "rsi"])
        dedup = engine.deduplicate_columns(df)
        assert list(dedup.columns) == ["close", "close_1", "rsi"]

    def test_compute_features_and_metadata(self, sample_ohlcv_dataframe: pd.DataFrame) -> None:
        engine = FeatureEngine(indicators=[SMA(10), EMA(10)])
        matrix_df, dataset_orm = engine.compute_features(
            sample_ohlcv_dataframe,
            symbol="NVDA",
            timeframe="1d",
            name="nvda_test_features",
        )

        assert isinstance(matrix_df, pd.DataFrame)
        assert isinstance(dataset_orm, FeatureDataset)
        assert dataset_orm.symbol == "NVDA"
        assert dataset_orm.rows_count == 60
        assert dataset_orm.cols_count == len(matrix_df.columns)
        assert "SMA_10" in matrix_df.columns
        assert "EMA_10" in matrix_df.columns
        assert "is_swing_high" in matrix_df.columns

    def test_incremental_feature_updates(self, sample_ohlcv_dataframe: pd.DataFrame) -> None:
        engine = FeatureEngine(indicators=[SMA(10)])

        initial_df = sample_ohlcv_dataframe.iloc[:40]
        new_df = sample_ohlcv_dataframe.iloc[40:]

        matrix_initial, dataset_initial = engine.compute_features(
            initial_df, symbol="NVDA", timeframe="1d", name="nvda_inc_test"
        )

        updated_matrix, updated_dataset = engine.compute_incremental_features(
            new_df=new_df,
            existing_matrix=matrix_initial,
            existing_dataset=dataset_initial,
            warmup_bars=20,
        )

        assert len(updated_matrix) == 60
        assert updated_dataset.rows_count == 60
        assert updated_dataset.end_time > dataset_initial.end_time


@pytest.mark.asyncio(loop_scope="function")
class TestFeatureEngineAsync:
    async def test_sqlite_storage_with_dependency_injection(
        self, sample_ohlcv_dataframe: pd.DataFrame
    ) -> None:
        db = DatabaseManager()
        db.initialize("sqlite+aiosqlite:///:memory:")

        async with db.engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

        # Inject db_manager dependency into FeatureEngine
        engine = FeatureEngine(db_manager=db, indicators=[SMA(10)])
        _, dataset_orm = engine.compute_features(
            sample_ohlcv_dataframe, symbol="AAPL", name="aapl_features"
        )

        dataset_id = await engine.save_features_to_sqlite(dataset_orm)
        assert dataset_id is not None

        async with db.session() as session:
            fetched = await session.get(FeatureDataset, dataset_id)
            assert fetched is not None
            assert fetched.symbol == "AAPL"
            assert fetched.rows_count == 60

        await db.close()
