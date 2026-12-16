"""
AlphaQuant AI - Unit Tests for Validation Laboratory (Milestone 1)
"""

import numpy as np
import pandas as pd
import pytest

from alphaquant.validation.models import ValidationConfig, ValidationStatus
from alphaquant.validation.monte_carlo.simulator import MonteCarloSimulator
from alphaquant.validation.overfitting.detector import OverfittingDetector
from alphaquant.validation.report.generator import ValidationReportGenerator
from alphaquant.validation.robustness.sensitivity import SensitivityAnalyzer
from alphaquant.validation.stress_testing.engine import StressTestingEngine
from alphaquant.validation.suite import ValidationSuite
from alphaquant.validation.walk_forward.engine import WalkForwardEngine


@pytest.fixture
def mock_price_data():
    dates = pd.date_range(start="2024-01-01", periods=200, freq="D")
    np.random.seed(42)
    returns = np.random.normal(loc=0.001, scale=0.015, size=200)
    price = 1.0 + np.cumsum(returns)
    df = pd.DataFrame(
        {
            "open": price * 0.99,
            "high": price * 1.01,
            "low": price * 0.98,
            "close": price,
            "volume": 1000,
        },
        index=dates,
    )
    return df


@pytest.fixture
def mock_returns():
    np.random.seed(42)
    return pd.Series(np.random.normal(0.001, 0.015, 200))


def test_walk_forward_engine(mock_price_data):
    engine = WalkForwardEngine(num_windows=3)
    windows = engine.create_windows(mock_price_data)
    assert len(windows) == 3

    def opt_fn(df):
        return {"fast": 10, "slow": 20}, 1.5

    def eval_fn(df, params):
        return 1.2

    metrics = engine.evaluate(mock_price_data, opt_fn, eval_fn)
    assert metrics.num_windows == 3
    assert metrics.is_sharpe_mean == 1.5
    assert metrics.oos_sharpe_mean == 1.2
    assert metrics.walk_forward_efficiency == 0.8
    assert metrics.passed is True


def test_monte_carlo_simulator(mock_returns):
    sim = MonteCarloSimulator(num_simulations=100)
    metrics = sim.simulate(mock_returns)
    assert metrics.num_simulations == 100
    assert metrics.median_sharpe > -10.0
    assert 0.0 <= metrics.drawdown_95_percentile <= 1.0


def test_overfitting_detector(mock_returns):
    detector = OverfittingDetector()
    dsr = detector.compute_deflated_sharpe_ratio(mock_returns, num_trials=5)
    assert 0.0 <= dsr <= 1.0

    # Test leakage detection
    features = pd.DataFrame({"feat_normal": mock_returns, "feat_leaked": mock_returns * 0.99})
    target = mock_returns
    has_leakage, logs = detector.detect_data_leakage(features, target)
    assert has_leakage is True
    assert len(logs) >= 1


def test_sensitivity_analyzer(mock_price_data):
    analyzer = SensitivityAnalyzer()

    def eval_fn(data, params):
        return 1.5 if params["p"] == 10 else 1.2

    metrics = analyzer.analyze(
        mock_price_data,
        baseline_params={"p": 10},
        param_grid={"p": [8, 9, 10, 11, 12]},
        eval_fn=eval_fn,
    )
    assert metrics.baseline_sharpe == 1.5
    assert metrics.passed is True


def test_stress_testing_engine(mock_price_data):
    engine = StressTestingEngine()

    def eval_fn(df):
        return 1.2

    metrics = engine.evaluate(mock_price_data, eval_fn)
    assert metrics.baseline_sharpe == 1.2
    assert metrics.passed is True


def test_validation_suite_end_to_end(mock_price_data, mock_returns):
    suite = ValidationSuite()

    def opt_fn(df):
        return {"param": 1}, 1.8

    def eval_fn(df, params):
        return 1.4

    features = pd.DataFrame({"normal": np.random.normal(0, 1, 200)}, index=mock_returns.index)

    result = suite.run_full_validation(
        strategy_id="MA_CROSS_EURUSD",
        price_data=mock_price_data,
        returns_series=mock_returns,
        baseline_params={"param": 1},
        param_grid={"param": [1, 2]},
        optimize_fn=opt_fn,
        evaluate_fn=eval_fn,
        features=features,
        target=mock_returns,
    )

    assert result.strategy_id == "MA_CROSS_EURUSD"
    assert result.walk_forward is not None
    assert result.monte_carlo is not None
    assert result.sensitivity is not None
    assert result.stress_test is not None
    assert result.overfitting is not None
    # This return series breaches the 25% tail drawdown limit; validation must reject it.
    assert result.passed is False
    assert any("Monte Carlo Failed" in reason for reason in result.summary_reasons)

    # Generate Report
    report_md = ValidationReportGenerator.generate_markdown(result)
    assert "# 🧪 AlphaQuant AI - Strategy Validation Report" in report_md
    assert "Monte Carlo Failed" in report_md
