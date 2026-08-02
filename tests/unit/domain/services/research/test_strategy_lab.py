"""
Unit tests for Strategy Research Laboratory modules:
Metadata Repository, DatasetManager, Experiment, ResearchSession, and StrategyLab.
"""

from decimal import Decimal
import pytest
import pandas as pd
import numpy as np

from alphaquant.domain.services.research import (
    DatasetManager,
    Experiment,
    ExperimentResult,
    ExperimentState,
    ResearchSession,
    SQLiteMetadataRepository,
    StrategyLab,
)
from alphaquant.shared.kernel.types import Symbol


@pytest.fixture
def sample_dataset():
    df = pd.DataFrame(
        {
            "open": [100.0, 102.0, 101.0, 105.0, 104.0],
            "high": [103.0, 104.0, 106.0, 107.0, 108.0],
            "low": [99.0, 101.0, 100.0, 103.0, 102.0],
            "close": [102.0, 101.0, 105.0, 104.0, 107.0],
            "volume": [1000, 1200, 1100, 1300, 1400],
        },
        index=pd.date_range("2023-01-01", periods=5, freq="D"),
    )
    return df


def test_dataset_manager(sample_dataset):
    dm = DatasetManager()
    version = dm.register_dataset("BTC_USD", sample_dataset, [Symbol("BTC-USD")])

    assert version.name == "BTC_USD"
    assert version.row_count == 5
    assert len(version.content_hash) == 64

    fetched = dm.get_dataset("BTC_USD")
    assert len(fetched) == 5

    splits = dm.create_splits("BTC_USD", train_ratio=0.6, val_ratio=0.2, test_ratio=0.2)
    assert len(splits.train_df) == 3


def test_sqlite_metadata_repository():
    repo = SQLiteMetadataRepository(db_path=":memory:")
    lab = StrategyLab(metadata_repo=repo)

    dm = lab.dataset_manager
    df = pd.DataFrame({"close": [10.0, 11.0, 12.0]}, index=pd.date_range("2023-01-01", periods=3))
    dm.register_dataset("TEST_DATA", df, [Symbol("TEST")])

    session = lab.create_session("Momentum Study", "Quant Researcher")
    exp = lab.create_experiment(
        session_id=session.id,
        strategy_name="MA_Crossover",
        parameters={"fast_period": 10, "slow_period": 30},
        dataset_name="TEST_DATA",
    )

    def dummy_eval_fn(data: pd.DataFrame, params: dict):
        return ExperimentResult(
            sharpe_ratio=1.85,
            cagr=0.25,
            max_drawdown=0.10,
            win_rate=0.60,
            total_return=0.35,
            volatility=0.15,
        )

    completed_exp = lab.run_experiment(exp.id, dummy_eval_fn)
    assert completed_exp.state == ExperimentState.COMPLETED

    # Verify persisted in SQLite
    saved_meta = repo.get_metadata(exp.id)
    assert saved_meta is not None
    assert saved_meta.strategy_name == "MA_Crossover"
    assert saved_meta.parameters["fast_period"] == 10

    metrics = repo.get_metrics(exp.id)
    assert metrics["sharpe_ratio"] == 1.85


def test_experiment_reproducibility(sample_dataset):
    lab = StrategyLab(metadata_repo=SQLiteMetadataRepository(":memory:"))
    lab.dataset_manager.register_dataset("SAMPLE", sample_dataset, [Symbol("AAPL")])

    session = lab.create_session("Reproducibility Test", "Lead Engineer")
    exp = lab.create_experiment(session.id, "RSI_Strategy", {"period": 14}, "SAMPLE")

    def eval_fn(df, params):
        return ExperimentResult(
            sharpe_ratio=2.1,
            cagr=0.30,
            max_drawdown=0.08,
            win_rate=0.65,
            total_return=0.45,
            volatility=0.12,
        )

    lab.run_experiment(exp.id, eval_fn)

    # Test reproducibility verification
    is_reproducible, new_res = lab.reproduce_experiment(exp.id, eval_fn)
    assert is_reproducible is True
    assert new_res.sharpe_ratio == 2.1


def test_experiment_comparison(sample_dataset):
    lab = StrategyLab(metadata_repo=SQLiteMetadataRepository(":memory:"))
    lab.dataset_manager.register_dataset("SAMPLE", sample_dataset, [Symbol("AAPL")])

    session = lab.create_session("Comparison Test", "Researcher")

    exp1 = lab.create_experiment(session.id, "StrategyA", {"lr": 0.01}, "SAMPLE")
    exp2 = lab.create_experiment(session.id, "StrategyA", {"lr": 0.05}, "SAMPLE")

    def eval1(df, params):
        return ExperimentResult(sharpe_ratio=1.5, cagr=0.15, max_drawdown=0.12, win_rate=0.55, total_return=0.20, volatility=0.10)

    def eval2(df, params):
        return ExperimentResult(sharpe_ratio=2.5, cagr=0.35, max_drawdown=0.08, win_rate=0.68, total_return=0.50, volatility=0.14)

    lab.run_experiment(exp1.id, eval1)
    lab.run_experiment(exp2.id, eval2)

    comp = lab.compare_experiments([exp1.id, exp2.id])
    assert comp.best_experiment_id == exp2.id
    assert comp.metrics_matrix["sharpe_ratio"] == [1.5, 2.5]
    assert comp.parameter_diffs["lr"] == [0.01, 0.05]
