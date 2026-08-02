"""
Unit tests for Strategy Robustness Analyzer module.
"""

from decimal import Decimal
import pytest
import pandas as pd
import numpy as np

from alphaquant.domain.services.research.robustness_analyzer import (
    PillarScore,
    RobustnessPillar,
    RobustnessReport,
    StrategyRobustnessAnalyzer,
)


@pytest.fixture
def sample_is_oos_returns():
    dates_is = pd.date_range("2023-01-01", periods=100, freq="D")
    dates_oos = pd.date_range("2023-04-11", periods=50, freq="D")

    rng = np.random.default_rng(seed=42)
    is_rets = pd.Series(rng.normal(0.002, 0.01, 100), index=dates_is)
    oos_rets = pd.Series(rng.normal(0.0015, 0.01, 50), index=dates_oos)

    return is_rets, oos_rets


def test_robustness_analyzer_scoring(sample_is_oos_returns):
    is_rets, oos_rets = sample_is_oos_returns
    analyzer = StrategyRobustnessAnalyzer()

    report = analyzer.evaluate_robustness(
        is_returns=is_rets,
        oos_returns=oos_rets,
        regime_performance={"Bull": 2.1, "Bear": 1.2, "Ranging": 0.8},
    )

    assert isinstance(report, RobustnessReport)
    assert 0.0 <= report.overall_robustness_score <= 100.0
    assert report.grade in ("EXCELLENT", "ROBUST", "MODERATE", "FRAGILE", "OVERFIT")
    assert len(report.pillar_scores) == 6
    assert len(report.recommendations) > 0


def test_oos_degradation_overfit_detection():
    analyzer = StrategyRobustnessAnalyzer()

    # Overfit returns (high IS, negative OOS)
    dates_is = pd.date_range("2023-01-01", periods=100, freq="D")
    dates_oos = pd.date_range("2023-04-11", periods=50, freq="D")

    rng = np.random.default_rng(seed=42)
    is_rets = pd.Series(rng.normal(0.005, 0.01, 100), index=dates_is)
    oos_rets = pd.Series(rng.normal(-0.002, 0.01, 50), index=dates_oos)

    pillar_score = analyzer.evaluate_oos_performance(is_rets, oos_rets)

    assert pillar_score.score <= 50.0
    assert "High overfit risk" in pillar_score.findings[0]
