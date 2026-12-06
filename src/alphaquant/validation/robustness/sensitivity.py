"""
AlphaQuant AI - Parameter Sensitivity & Robustness Analyzer

Perturbs strategy parameters across neighboring parameter space to test performance stability
and detect fragile over-optimized parameter cliffs.
"""

from __future__ import annotations

from typing import Any, Callable, Dict, List, Optional
import numpy as np
import pandas as pd

from alphaquant.validation.models import SensitivityMetrics, ValidationConfig


class SensitivityAnalyzer:
    """
    Evaluates strategy performance decay when parameters are perturbed +/- N% around optimal values.
    """

    def __init__(self, config: Optional[ValidationConfig] = None) -> None:
        self.config = config or ValidationConfig()

    def analyze(
        self,
        data: pd.DataFrame,
        baseline_params: Dict[str, Any],
        param_grid: Dict[str, List[Any]],
        eval_fn: Callable[[pd.DataFrame, Dict[str, Any]], float],
    ) -> SensitivityMetrics:
        """
        Runs sensitivity analysis across param_grid neighborhood.

        :param data: Evaluation market price dataset
        :param baseline_params: The optimized parameters being tested
        :param param_grid: Dictionary of parameter ranges around baseline
        :param eval_fn: Function taking data & params, returning Sharpe ratio
        """
        baseline_sharpe = eval_fn(data, baseline_params)

        grid_results: List[Dict[str, Any]] = []
        neighbor_sharpes: List[float] = []

        # Iterate through neighbor grid combinations
        import itertools

        param_names = list(param_grid.keys())
        param_values = list(param_grid.values())

        for combination in itertools.product(*param_values):
            test_params = dict(zip(param_names, combination))
            sharpe = eval_fn(data, test_params)

            neighbor_sharpes.append(sharpe)
            grid_results.append(
                {
                    "params": test_params,
                    "sharpe": round(sharpe, 4),
                    "is_baseline": test_params == baseline_params,
                }
            )

        if not neighbor_sharpes:
            return SensitivityMetrics(
                baseline_sharpe=round(baseline_sharpe, 4),
                neighbor_mean_sharpe=round(baseline_sharpe, 4),
                neighbor_min_sharpe=round(baseline_sharpe, 4),
                max_degradation=0.0,
                parameter_stability_index=1.0,
                passed=True,
                parameter_grid_results=[],
            )

        mean_neighbor = float(np.mean(neighbor_sharpes))
        min_neighbor = float(np.min(neighbor_sharpes))

        # Degradation = % drop from baseline to neighbor mean
        degradation = (
            (baseline_sharpe - mean_neighbor) / max(abs(baseline_sharpe), 1e-6)
            if baseline_sharpe > 0
            else 0.0
        )

        # Parameter stability index: proportion of neighbors achieving positive/acceptably stable Sharpe
        stable_count = sum(1 for s in neighbor_sharpes if s >= 0.7 * baseline_sharpe)
        stability_index = stable_count / len(neighbor_sharpes)

        passed = (
            degradation <= self.config.max_parameter_sensitivity_drop
            and stability_index >= 0.60
        )

        return SensitivityMetrics(
            baseline_sharpe=round(baseline_sharpe, 4),
            neighbor_mean_sharpe=round(mean_neighbor, 4),
            neighbor_min_sharpe=round(min_neighbor, 4),
            max_degradation=round(degradation, 4),
            parameter_stability_index=round(stability_index, 4),
            passed=passed,
            parameter_grid_results=grid_results,
        )
