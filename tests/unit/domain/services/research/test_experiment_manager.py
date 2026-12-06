"""
Unit tests for Experiment Manager module.
"""

from decimal import Decimal
import pytest
import pandas as pd
import numpy as np

from alphaquant.domain.services.research.dataset_manager import DatasetVersion
from alphaquant.domain.services.research.experiment import (
    Experiment,
    ExperimentResult,
    ExperimentState,
)
from alphaquant.domain.services.research.experiment_manager import (
    ExperimentFilter,
    ExperimentManager,
)


@pytest.fixture
def sample_experiments():
    ds_ver = DatasetVersion(
        name="DS_01",
        symbols=["BTC/USD"],
        start_date="2023-01-01",
        end_date="2023-12-31",
        resolution="1d",
        feature_columns=["close", "volume"],
        row_count=365,
        content_hash="dummy_hash_123",
    )

    e1 = Experiment(
        session_id="sess_1",
        strategy_name="TrendAlpha",
        parameters={"period": 14},
        dataset_version=ds_ver,
        tags=["trend", "daily"],
    )
    res1 = ExperimentResult(
        sharpe_ratio=2.5,
        cagr=0.30,
        max_drawdown=-0.08,
        win_rate=0.65,
        total_return=0.35,
        volatility=0.12,
    )
    e1.start()
    e1.complete(res1)

    e2 = Experiment(
        session_id="sess_1",
        strategy_name="MeanReversion",
        parameters={"window": 20},
        dataset_version=ds_ver,
        tags=["reversion"],
    )
    res2 = ExperimentResult(
        sharpe_ratio=1.2,
        cagr=0.15,
        max_drawdown=-0.15,
        win_rate=0.52,
        total_return=0.18,
        volatility=0.15,
    )
    e2.start()
    e2.complete(res2)

    return [e1, e2]


def test_experiment_manager_filtering_and_ranking(sample_experiments):
    manager = ExperimentManager()
    for e in sample_experiments:
        manager.register_experiment(e)

    assert len(manager.list_experiments()) == 2

    # Filter test
    filter_trend = ExperimentFilter(strategy_name="TrendAlpha")
    matches = manager.filter_experiments(filter_trend)
    assert len(matches) == 1
    assert matches[0].strategy_name == "TrendAlpha"

    # Top experiments test
    top = manager.get_top_experiments(metric="sharpe_ratio", top_k=1)
    assert len(top) == 1
    assert top[0].strategy_name == "TrendAlpha"

    # Export summary test
    summary_df = manager.export_summary_dataframe()
    assert len(summary_df) == 2
    assert "sharpe_ratio" in summary_df.columns
