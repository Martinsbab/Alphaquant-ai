"""
Unit tests for Walk-Forward Analysis and Cross-Validation module.
"""

from decimal import Decimal
import pytest
import pandas as pd
import numpy as np

from alphaquant.domain.services.research.walk_forward import (
    FoldType,
    WalkForwardFold,
    WalkForwardMetric,
    WalkForwardValidator,
)


@pytest.fixture
def sample_market_df():
    dates = pd.date_range("2023-01-01", periods=100, freq="D")
    df = pd.DataFrame(
        {
            "open": np.linspace(100, 200, 100),
            "high": np.linspace(102, 202, 100),
            "low": np.linspace(98, 198, 100),
            "close": np.linspace(101, 201, 100),
            "volume": 1000,
        },
        index=dates,
    )
    return df


def test_rolling_window_folds(sample_market_df):
    validator = WalkForwardValidator()
    folds = validator.generate_rolling_folds(
        df=sample_market_df,
        train_size=40,
        test_size=10,
        step=10,
    )

    assert len(folds) == 6
    assert folds[0].fold_type == FoldType.ROLLING
    assert len(folds[0].train_indices) == 40
    assert len(folds[0].test_indices) == 10
    assert folds[0].train_indices[0] == 0
    assert folds[0].test_indices[0] == 40


def test_expanding_window_folds(sample_market_df):
    validator = WalkForwardValidator()
    folds = validator.generate_expanding_folds(
        df=sample_market_df,
        min_train_size=40,
        test_size=10,
        step=10,
    )

    assert len(folds) == 6
    assert folds[0].fold_type == FoldType.EXPANDING
    assert len(folds[0].train_indices) == 40
    assert len(folds[1].train_indices) == 50
    assert len(folds[1].test_indices) == 10


def test_anchored_folds(sample_market_df):
    validator = WalkForwardValidator()
    folds = validator.generate_anchored_folds(
        df=sample_market_df,
        anchor_idx=10,
        test_size=10,
        step=10,
    )

    assert len(folds) == 8
    assert folds[0].train_indices[0] == 0  # relative to sliced df


def test_purged_kfold_folds(sample_market_df):
    validator = WalkForwardValidator()
    folds = validator.generate_purged_kfold_folds(
        df=sample_market_df,
        n_splits=5,
        pct_embargo=0.02,
        purge_length=2,
    )

    assert len(folds) == 5
    first_fold = folds[0]
    assert first_fold.fold_type == FoldType.PURGED_K_FOLD
    assert len(first_fold.test_indices) == 20
    assert len(first_fold.embargo_indices) == 2  # 2% of 100 = 2 bars embargoed


def test_walk_forward_evaluation(sample_market_df):
    validator = WalkForwardValidator()
    folds = validator.generate_rolling_folds(
        df=sample_market_df,
        train_size=40,
        test_size=10,
        step=10,
    )

    # Strategy mock function: returns 1% return on test dates
    def dummy_strategy_eval(train_df: pd.DataFrame, test_df: pd.DataFrame) -> pd.Series:
        return pd.Series(0.005, index=test_df.index)

    metric = validator.evaluate(sample_market_df, folds, dummy_strategy_eval)

    assert isinstance(metric, WalkForwardMetric)
    assert metric.oos_win_rate == 1.0
    assert len(metric.cumulative_returns) == 60  # 6 folds * 10 test days
    assert metric.cumulative_returns.iloc[-1] > 0
    assert len(metric.fold_boundaries) == 6
