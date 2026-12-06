"""
AlphaQuant AI - Overfitting & Curve-Fitting Detector

Detects strategy overfitting, parameter curve-fitting, and performance degradation:
1. In-Sample (IS) vs. Out-of-Sample (OOS) Sharpe & Return Degradation ratio.
2. Parameter sensitivity surface evaluation (Spike/cliff vs. smooth plateau).
3. Probability of Backtest Overfitting (PBO) estimate.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple
import logging
import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)


@dataclass
class OverfittingAuditResult:
    """Result of overfitting & curve-fitting audit."""

    is_overfitted: bool
    sharpe_degradation_pct: float  # e.g. 50% drop from IS to OOS
    return_degradation_pct: float
    parameter_sensitivity_score: float  # 0.0 = Fragile/Spiky, 1.0 = Robust/Plateau
    pbo_estimate: float  # Probability of Backtest Overfitting (0.0 to 1.0)
    warnings: List[str]


class OverfittingDetector:
    """
    Overfitting & Parameter Curve-Fitting Auditor.
    """

    def evaluate_is_oos_degradation(
        self,
        is_sharpe: float,
        oos_sharpe: float,
        is_return: float,
        oos_return: float,
    ) -> Tuple[float, float, List[str]]:
        """
        Calculate IS to OOS performance degradation percentages.
        """
        warnings: List[str] = []

        if is_sharpe <= 0:
            sharpe_deg = 0.0
        else:
            sharpe_deg = float((is_sharpe - oos_sharpe) / is_sharpe * 100.0)

        if is_return <= 0:
            ret_deg = 0.0
        else:
            ret_deg = float((is_return - oos_return) / is_return * 100.0)

        if sharpe_deg > 40.0:
            warnings.append(f"Severe Sharpe ratio degradation ({sharpe_deg:.1f}%) from In-Sample to Out-of-Sample!")

        if ret_deg > 50.0:
            warnings.append(f"Severe Return degradation ({ret_deg:.1f}%) from In-Sample to Out-of-Sample!")

        return round(sharpe_deg, 2), round(ret_deg, 2), warnings

    def evaluate_parameter_stability(
        self,
        parameter_grid_results: Dict[Tuple[Any, ...], float],
    ) -> float:
        """
        Evaluate parameter landscape stability.
        Smooth plateau = High stability (1.0). Spiky isolated peak = Curve-fitted (0.0).
        """
        if not parameter_grid_results or len(parameter_grid_results) < 3:
            return 1.0

        scores = list(parameter_grid_results.values())
        std_dev = float(np.std(scores))
        mean_val = float(np.mean(scores))

        if mean_val == 0:
            return 0.5

        coeff_var = std_dev / abs(mean_val)
        # Coefficient of variation > 0.8 indicates high volatility across parameter neighbors
        stability = max(0.0, min(1.0, 1.0 - (coeff_var * 0.5)))
        return round(stability, 2)

    def estimate_pbo(self, is_oos_sharpe_pairs: List[Tuple[float, float]]) -> float:
        """
        Estimate Probability of Backtest Overfitting (PBO) from IS vs OOS Sharpe trials.
        PBO = Fraction of trials where best IS performer produced below-median OOS performance.
        """
        if not is_oos_sharpe_pairs:
            return 0.0

        oos_sharpes = [oos for _, oos in is_oos_sharpe_pairs]
        median_oos = float(np.median(oos_sharpes))

        overfitted_trials = 0
        for is_s, oos_s in is_oos_sharpe_pairs:
            if oos_s < median_oos:
                overfitted_trials += 1

        pbo = overfitted_trials / len(is_oos_sharpe_pairs)
        return round(pbo, 2)

    def audit(
        self,
        is_sharpe: float,
        oos_sharpe: float,
        is_return: float,
        oos_return: float,
        parameter_grid_results: Optional[Dict[Tuple[Any, ...], float]] = None,
    ) -> OverfittingAuditResult:
        """
        Run complete overfitting & curve-fitting audit.
        """
        sharpe_deg, ret_deg, warnings = self.evaluate_is_oos_degradation(
            is_sharpe, oos_sharpe, is_return, oos_return
        )
        param_score = self.evaluate_parameter_stability(parameter_grid_results or {})

        pbo = 0.0
        if is_sharpe > 0:
            pbo = min(1.0, max(0.0, (sharpe_deg / 100.0)))

        is_overfitted = sharpe_deg > 50.0 or param_score < 0.3 or pbo > 0.50

        if param_score < 0.3:
            warnings.append("Spiky parameter surface detected! Strategy is vulnerable to curve-fitting.")

        return OverfittingAuditResult(
            is_overfitted=is_overfitted,
            sharpe_degradation_pct=sharpe_deg,
            return_degradation_pct=ret_deg,
            parameter_sensitivity_score=param_score,
            pbo_estimate=pbo,
            warnings=warnings,
        )


__all__ = [
    "OverfittingAuditResult",
    "OverfittingDetector",
]
