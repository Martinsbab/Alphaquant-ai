"""
AlphaQuant AI - Validation Laboratory Suite Orchestrator

Unified orchestrator executing all 6 validation laboratory modules:
1. Walk-Forward Optimization Engine
2. Monte Carlo Simulation
3. Parameter Sensitivity & Robustness Analysis
4. Stress & Market Regime Stability Testing
5. Overfitting & Data Leakage Detection
6. Forward Testing & Paper Drift Evaluation

Enforces the Exit Criterion: A strategy MUST pass validation before it can be paper traded.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Callable, Dict, List, Optional, Tuple
import logging
import pandas as pd

from alphaquant.validation.forward_testing.evaluator import ForwardTestingEvaluator
from alphaquant.validation.models import (
    ValidationConfig,
    ValidationResult,
    ValidationStatus,
)
from alphaquant.validation.monte_carlo.simulator import MonteCarloSimulator
from alphaquant.validation.overfitting.detector import OverfittingDetector
from alphaquant.validation.robustness.sensitivity import SensitivityAnalyzer
from alphaquant.validation.stress_testing.engine import StressTestingEngine
from alphaquant.validation.walk_forward.engine import WalkForwardEngine

logger = logging.getLogger(__name__)


class ValidationSuite:
    """
    Institutional Validation Laboratory Orchestrator.
    """

    def __init__(self, config: Optional[ValidationConfig] = None) -> None:
        self.config = config or ValidationConfig()
        self.walk_forward_engine = WalkForwardEngine(config=self.config)
        self.monte_carlo_sim = MonteCarloSimulator(config=self.config)
        self.sensitivity_analyzer = SensitivityAnalyzer(config=self.config)
        self.stress_engine = StressTestingEngine(config=self.config)
        self.overfitting_detector = OverfittingDetector(config=self.config)
        self.forward_evaluator = ForwardTestingEvaluator(config=self.config)

    def run_full_validation(
        self,
        strategy_id: str,
        price_data: pd.DataFrame,
        returns_series: pd.Series,
        baseline_params: Dict[str, Any],
        param_grid: Dict[str, List[Any]],
        optimize_fn: Callable[[pd.DataFrame], Tuple[Dict[str, Any], float]],
        evaluate_fn: Callable[[pd.DataFrame, Dict[str, Any]], float],
        features: Optional[pd.DataFrame] = None,
        target: Optional[pd.Series] = None,
        paper_returns: Optional[pd.Series] = None,
    ) -> ValidationResult:
        """
        Executes complete end-to-end validation laboratory pipeline.
        """
        summary_reasons: List[str] = []

        # 1. Walk Forward Validation
        logger.info("Executing Walk-Forward Validation...")
        wf_metrics = self.walk_forward_engine.evaluate(price_data, optimize_fn, evaluate_fn)
        if not wf_metrics.passed:
            summary_reasons.append(
                f"Walk-Forward Failed: OOS Sharpe={wf_metrics.oos_sharpe_mean} < {self.config.min_oos_sharpe} "
                f"or WFE={wf_metrics.walk_forward_efficiency * 100:.1f}% < {self.config.min_walk_forward_efficiency * 100:.1f}%"
            )

        # 2. Monte Carlo Simulation
        logger.info("Executing Monte Carlo Simulation...")
        mc_metrics = self.monte_carlo_sim.simulate(returns_series)
        if not mc_metrics.passed:
            summary_reasons.append(
                f"Monte Carlo Failed: 95% Drawdown={mc_metrics.drawdown_95_percentile * 100:.1f}% > "
                f"{self.config.max_monte_carlo_drawdown_95 * 100:.1f}% or Ruin Prob={mc_metrics.ruin_probability * 100:.1f}%"
            )

        # 3. Parameter Sensitivity Analysis
        logger.info("Executing Parameter Sensitivity Analysis...")
        sens_metrics = self.sensitivity_analyzer.analyze(
            price_data, baseline_params, param_grid, evaluate_fn
        )
        if not sens_metrics.passed:
            summary_reasons.append(
                f"Sensitivity Failed: Drop={sens_metrics.max_degradation * 100:.1f}% > "
                f"{self.config.max_parameter_sensitivity_drop * 100:.1f}%"
            )

        # 4. Stress Testing & Regime Stability
        logger.info("Executing Stress & Regime Testing...")
        eval_simple = lambda df: evaluate_fn(df, baseline_params)
        stress_metrics = self.stress_engine.evaluate(price_data, eval_simple)
        if not stress_metrics.passed:
            summary_reasons.append(
                f"Stress Testing Failed: Worst Regime Sharpe={stress_metrics.worst_regime_sharpe} or "
                f"Stability={stress_metrics.regime_stability_score * 100:.1f}%"
            )

        # 5. Overfitting & Data Leakage Detection
        logger.info("Executing Overfitting & Leakage Detection...")
        overfit_metrics = self.overfitting_detector.evaluate(
            returns_series, features=features, target=target
        )
        if not overfit_metrics.passed:
            summary_reasons.append(
                f"Overfitting Check Failed: DSR={overfit_metrics.deflated_sharpe_ratio:.2f}, "
                f"PBO={overfit_metrics.pbo_probability:.2f}, Leakage={overfit_metrics.data_leakage_detected}"
            )

        # 6. Optional Forward Testing Evaluation
        forward_metrics = None
        if paper_returns is not None and not paper_returns.empty:
            logger.info("Evaluating Forward Paper Trading Performance...")
            forward_metrics = self.forward_evaluator.evaluate(returns_series, paper_returns)
            if not forward_metrics.passed:
                summary_reasons.append(
                    f"Forward Testing Failed: Drift Detected={forward_metrics.drift_detected}"
                )

        overall_passed = len(summary_reasons) == 0
        overall_status = ValidationStatus.PASSED if overall_passed else ValidationStatus.FAILED

        return ValidationResult(
            strategy_id=strategy_id,
            timestamp=datetime.now(timezone.utc).isoformat(),
            overall_status=overall_status,
            walk_forward=wf_metrics,
            monte_carlo=mc_metrics,
            sensitivity=sens_metrics,
            stress_test=stress_metrics,
            overfitting=overfit_metrics,
            forward_test=forward_metrics,
            summary_reasons=summary_reasons,
        )
