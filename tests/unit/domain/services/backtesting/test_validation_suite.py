"""
Unit tests for Institutional Backtest Validation Subpackage:
- LeakageDetector
- OverfittingDetector
- WalkForwardValidator
- MonteCarloValidator
- RegimeValidator
- StressTester
- ForwardTestEngine
- ValidationReportGenerator
"""

from datetime import datetime, timezone
from decimal import Decimal
import numpy as np
import pandas as pd
import pytest

from alphaquant.domain.services.backtesting.validation import (
    BacktestIntegrityCertificate,
    ForwardTestEngine,
    LeakageDetector,
    MarketRegime,
    MonteCarloValidator,
    OverfittingDetector,
    RegimeValidator,
    StressTester,
    ValidationReportGenerator,
    WalkForwardValidator,
)


def test_leakage_detector_auditing():
    detector = LeakageDetector()

    dates = pd.date_range("2026-01-01", periods=10, freq="1D")
    df_feat = pd.DataFrame({"feat": np.random.randn(10)}, index=dates)

    # Signal timestamp earlier than feature timestamp -> violation
    sig_dates = pd.date_range("2025-12-31", periods=10, freq="1D")
    df_sig = pd.DataFrame({"sig": [1] * 10}, index=sig_dates)
    df_exec = pd.DataFrame({"exec": [1] * 10}, index=dates)

    result = detector.audit_pipeline(df_feat, df_sig, df_exec)
    assert result.has_leakage is True
    assert len(result.violations) > 0


def test_overfitting_detector_evaluation():
    detector = OverfittingDetector()

    # Severe degradation IS Sharpe 2.5 -> OOS Sharpe 0.5 (80% drop)
    res = detector.audit(is_sharpe=2.5, oos_sharpe=0.5, is_return=0.30, oos_return=0.05)

    assert res.is_overfitted is True
    assert res.sharpe_degradation_pct == 80.0
    assert len(res.warnings) > 0


def test_walk_forward_validator_rolling_windows():
    validator = WalkForwardValidator(train_window_bars=50, test_window_bars=10, min_wfe_threshold_pct=50.0)

    dates = pd.date_range("2026-01-01", periods=100, freq="1D")
    df_data = pd.DataFrame({"close": np.random.randn(100)}, index=dates)

    slices = validator.generate_slices(df_data)
    assert len(slices) >= 4

    slice_metrics = [
        (0.20, 0.15, 2.0, 1.5),  # WFE = 75%
        (0.25, 0.18, 2.2, 1.8),  # WFE = 72%
    ]
    res = validator.evaluate_walk_forward(slice_metrics)

    assert res.is_robust is True
    assert res.mean_wfe_pct > 50.0


def test_monte_carlo_validator_bootstrap():
    validator = MonteCarloValidator(num_iterations=100, ruin_threshold_pct=50.0)
    trade_returns = [0.02, 0.015, -0.01, 0.03, -0.005, 0.01, -0.008]

    res = validator.run_bootstrap_simulation(trade_returns, initial_capital=100000.0)

    assert res.num_iterations == 100
    assert res.mean_return_pct is not None
    assert res.risk_of_ruin_prob == 0.0


def test_regime_validator_classification():
    validator = RegimeValidator()

    dates = pd.date_range("2026-01-01", periods=50, freq="1D")
    prices = pd.DataFrame({"close": np.linspace(100, 150, 50)}, index=dates)
    strat_rets = pd.Series(np.random.normal(0.001, 0.01, 50), index=dates)

    res = validator.evaluate_regimes(prices, strat_rets)
    assert len(res.regime_metrics) == 4
    assert res.best_regime is not None


def test_stress_tester_scenarios():
    tester = StressTester()

    res = tester.run_all_stress_tests(initial_equity=100000.0, leverage=2.0)

    assert len(res.scenario_results) == 3
    assert res.worst_scenario is not None


def test_forward_test_distribution_drift():
    engine = ForwardTestEngine()

    bt_pnls = [100.0, 120.0, 90.0, 150.0, 110.0, 130.0]
    fw_pnls = [105.0, 115.0, 95.0, 140.0, 108.0, 125.0]

    res = engine.validate_forward_results(bt_pnls, fw_pnls)
    assert res.has_distribution_drift is False


def test_validation_report_generator_certificate():
    reporter = ValidationReportGenerator()

    leakage = LeakageDetector().audit_pipeline(pd.DataFrame(), pd.DataFrame(), pd.DataFrame())
    overfitting = OverfittingDetector().audit(2.0, 1.8, 0.20, 0.18)
    wf = WalkForwardValidator().evaluate_walk_forward([(0.20, 0.15, 2.0, 1.5)])
    mc = MonteCarloValidator(num_iterations=10).run_bootstrap_simulation([0.01, 0.02])
    regimes = RegimeValidator().evaluate_regimes(
        pd.DataFrame({"close": np.linspace(100, 120, 30)}, index=pd.date_range("2026-01-01", periods=30)),
        pd.Series(0.001, index=pd.date_range("2026-01-01", periods=30))
    )
    stress = StressTester().run_all_stress_tests(100000.0, 1.0)

    cert = reporter.generate_certificate("Momentum_v1", leakage, overfitting, wf, mc, regimes, stress)
    assert isinstance(cert, BacktestIntegrityCertificate)
    assert cert.overall_passed is True

    md_report = reporter.generate_markdown_report(cert)
    assert "Institutional Backtest Integrity Certificate" in md_report
