"""
Unit tests for Strategy Comparator module.
"""

import os
from decimal import Decimal
import pytest
import pandas as pd
import numpy as np

from alphaquant.domain.services.research.strategy_comparator import (
    ComparisonReport,
    StrategyComparator,
    StrategyPerformanceProfile,
)


@pytest.fixture
def sample_strategy_returns():
    dates = pd.date_range("2023-01-01", periods=100, freq="D")
    rng = np.random.default_rng(seed=42)

    rets_a = pd.Series(rng.normal(0.002, 0.01, 100), index=dates)
    rets_b = pd.Series(rng.normal(0.001, 0.02, 100), index=dates)
    rets_c = pd.Series(rng.normal(0.003, 0.015, 100), index=dates)

    return {
        "Trend_Follower": rets_a,
        "Mean_Reversion": rets_b,
        "ML_Alpha": rets_c,
    }


def test_strategy_comparator_metrics(sample_strategy_returns):
    comparator = StrategyComparator()
    report = comparator.compare_strategies(sample_strategy_returns)

    assert isinstance(report, ComparisonReport)
    assert len(report.profiles) == 3
    assert report.best_strategy_name in sample_strategy_returns
    assert len(report.best_by_metric) > 0

    p_first = report.profiles[0]
    assert isinstance(p_first.sharpe_ratio, float)
    assert isinstance(p_first.sortino_ratio, float)
    assert isinstance(p_first.calmar_ratio, float)
    assert isinstance(p_first.profit_factor, float)
    assert isinstance(p_first.expectancy, float)
    assert isinstance(p_first.cagr, float)
    assert isinstance(p_first.max_drawdown, float)
    assert isinstance(p_first.recovery_factor, float)
    assert isinstance(p_first.win_rate, float)
    assert isinstance(p_first.kelly_fraction, float)
    assert isinstance(p_first.max_consecutive_losses, int)


def test_generate_html_and_pdf_reports(sample_strategy_returns, tmp_path):
    comparator = StrategyComparator()
    report = comparator.compare_strategies(sample_strategy_returns)

    html = comparator.generate_html_report(report)
    assert "<!DOCTYPE html>" in html
    assert "Trend_Follower" in html
    assert "Comparison Matrix" in html

    pdf_out = str(tmp_path / "comparison_report.pdf")
    generated_path = comparator.generate_pdf_report(report, pdf_out)
    assert os.path.exists(generated_path)
