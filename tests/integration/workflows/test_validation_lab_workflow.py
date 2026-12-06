"""
AlphaQuant AI - Integration Workflow 3: Validation Laboratory & Exit Criteria (Scenarios 21-30)

Validates Walk-Forward Optimization, Monte Carlo Resampling, Parameter Sensitivity,
Stress Testing under Volatility Shocks, Overfitting Detection (DSR/PBO), Data Leakage Scans,
and Automated Validation Gatekeeping Reports.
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


# Scenario 21: Walk-Forward Window Splitting & In-Sample / Out-of-Sample Window Creation
def test_scenario_21_walk_forward_window_creation(realistic_forex_data):
    engine = WalkForwardEngine(num_windows=4, is_ratio=0.70)
    windows = engine.create_windows(realistic_forex_data)

    assert len(windows) == 4
    assert windows[0].is_start < windows[0].is_end
    assert windows[0].is_end <= windows[0].oos_start
    assert windows[0].oos_start < windows[0].oos_end


# Scenario 22: Walk-Forward Efficiency (WFE) Calculation (Pass)
def test_scenario_22_walk_forward_efficiency_pass(realistic_forex_data):
    engine = WalkForwardEngine(num_windows=3)

    def opt_fn(df):
        return {"fast": 10, "slow": 30}, 1.8 # IS Sharpe = 1.8

    def eval_fn(df, params):
        return 1.4 # OOS Sharpe = 1.4 -> WFE = 1.4 / 1.8 = 77.7%

    metrics = engine.evaluate(realistic_forex_data, opt_fn, eval_fn)

    assert metrics.num_windows == 3
    assert metrics.is_sharpe_mean == 1.8
    assert metrics.oos_sharpe_mean == 1.4
    assert metrics.walk_forward_efficiency == 0.7778
    assert metrics.passed is True


# Scenario 23: Walk-Forward Efficiency (WFE) Rejection (Overfitted IS vs Poor OOS)
def test_scenario_23_walk_forward_efficiency_rejection(realistic_forex_data):
    config = ValidationConfig(min_walk_forward_efficiency=0.50)
    engine = WalkForwardEngine(config=config, num_windows=3)

    def opt_fn(df):
        return {"fast": 10}, 2.5 # High IS Sharpe = 2.5

    def eval_fn(df, params):
        return 0.4 # Degraded OOS Sharpe = 0.4 -> WFE = 0.4 / 2.5 = 16.0% (< 50%)

    metrics = engine.evaluate(realistic_forex_data, opt_fn, eval_fn)
    assert metrics.passed is False


# Scenario 24: Monte Carlo Resampling & 95th Percentile Drawdown Bounds
def test_scenario_24_monte_carlo_resampling():
    np.random.seed(42)
    returns = pd.Series(np.random.normal(0.001, 0.015, 200))

    sim = MonteCarloSimulator(num_simulations=200)
    metrics = sim.simulate(returns)

    assert metrics.num_simulations == 200
    assert metrics.median_sharpe > 0
    assert 0.0 <= metrics.drawdown_95_percentile <= 1.0
    assert metrics.ruin_probability <= 0.05
    assert metrics.passed is True


# Scenario 25: Parameter Sensitivity Neighborhood Perturbation (Pass)
def test_scenario_25_sensitivity_analysis_pass(realistic_forex_data):
    analyzer = SensitivityAnalyzer()

    def eval_fn(data, params):
        p = params["p"]
        return 1.5 if p == 10 else 1.35 # Mild 10% drop

    metrics = analyzer.analyze(
        realistic_forex_data,
        baseline_params={"p": 10},
        param_grid={"p": [8, 9, 10, 11, 12]},
        eval_fn=eval_fn,
    )

    assert metrics.baseline_sharpe == 1.5
    assert metrics.max_degradation <= 0.30
    assert metrics.passed is True


# Scenario 26: Stress Testing under Synthetic Volatility Shock
def test_scenario_26_stress_testing_volatility_shock(realistic_forex_data):
    engine = StressTestingEngine()

    def eval_fn(df):
        return 1.2

    metrics = engine.evaluate(realistic_forex_data, eval_fn)
    assert metrics.baseline_sharpe == 1.2
    assert "shock_volatility_2x" in metrics.scenario_results
    assert metrics.passed is True


# Scenario 27: Marcos Lopez de Prado Deflated Sharpe Ratio (DSR)
def test_scenario_27_deflated_sharpe_ratio():
    np.random.seed(42)
    returns = pd.Series(np.random.normal(0.001, 0.01, 250))
    detector = OverfittingDetector()

    # DSR with 1 trial vs 20 trials
    dsr_1 = detector.compute_deflated_sharpe_ratio(returns, num_trials=1)
    dsr_20 = detector.compute_deflated_sharpe_ratio(returns, num_trials=20)

    assert 0.0 <= dsr_1 <= 1.0
    assert dsr_20 < dsr_1 # Multiple testing penalty reduces confidence


# Scenario 28: Lookahead Data Leakage Detection (Clean Features)
def test_scenario_28_data_leakage_clean():
    np.random.seed(42)
    returns = pd.Series(np.random.normal(0.0005, 0.01, 200))
    features = pd.DataFrame({"normal_feat": np.random.normal(0, 1, 200)})

    detector = OverfittingDetector()
    has_leakage, logs = detector.detect_data_leakage(features, returns)

    assert has_leakage is False
    assert len(logs) == 0


# Scenario 29: Lookahead Data Leakage Detection (Leaked Target Detection)
def test_scenario_29_data_leakage_detected():
    np.random.seed(42)
    target = pd.Series(np.random.normal(0.0005, 0.01, 200))
    # Artificially leak target into feature
    features = pd.DataFrame({"leaked_future": target * 0.999})

    detector = OverfittingDetector()
    has_leakage, logs = detector.detect_data_leakage(features, target)

    assert has_leakage is True
    assert len(logs) >= 1
    assert "Suspected target leakage" in logs[0]


# Scenario 30: Validation Suite Gatekeeper Enforcement (Exit Criteria Verification)
def test_scenario_30_validation_gatekeeper(realistic_forex_data):
    suite = ValidationSuite()
    np.random.seed(42)
    returns = pd.Series(np.random.normal(0.001, 0.015, 500), index=realistic_forex_data.index)

    def opt_fn(df):
        return {"param": 1}, 1.8

    def eval_fn(df, params):
        return 1.4

    features = pd.DataFrame({"clean": np.random.normal(0, 1, 500)}, index=returns.index)

    result = suite.run_full_validation(
        strategy_id="STRAT_VALIDATED_01",
        price_data=realistic_forex_data,
        returns_series=returns,
        baseline_params={"param": 1},
        param_grid={"param": [1, 2]},
        optimize_fn=opt_fn,
        evaluate_fn=eval_fn,
        features=features,
        target=returns,
    )

    assert result.strategy_id == "STRAT_VALIDATED_01"
    assert result.passed is True
    assert result.overall_status == ValidationStatus.PASSED

    # Generate Markdown Report
    report_md = ValidationReportGenerator.generate_markdown(result)
    assert "APPROVED FOR PAPER TRADING" in report_md
