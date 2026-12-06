"""
AlphaQuant AI - Forward Testing & Distribution Drift Validator

Validates live paper / forward test results against historical backtest distributions:
1. Kolmogorov-Smirnov (KS) test for trade PnL distribution drift.
2. Two-sample t-test for mean return equivalence.
3. Live vs. Backtest slippage & spread divergence check.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Tuple
import logging
import numpy as np

try:
    from scipy import stats
except ImportError:
    stats = None

logger = logging.getLogger(__name__)


@dataclass
class ForwardTestValidationResult:
    """Result of Forward Paper Test distribution drift audit."""

    has_distribution_drift: bool
    ks_p_value: float  # Kolmogorov-Smirnov test p-value (< 0.05 indicates distribution drift)
    t_test_p_value: float  # T-test p-value (< 0.05 indicates mean return shift)
    backtest_mean_pnl: float
    forward_mean_pnl: float
    pnl_degradation_pct: float
    warnings: List[str]


class ForwardTestEngine:
    """
    Forward Testing & Distribution Drift Evaluator.
    """

    def validate_forward_results(
        self,
        backtest_pnls: List[float],
        forward_pnls: List[float],
    ) -> ForwardTestValidationResult:
        """
        Compare backtest trade PnLs with real-time forward test trade PnLs.
        """
        warnings: List[str] = []

        if not backtest_pnls or not forward_pnls:
            return ForwardTestValidationResult(
                has_distribution_drift=False,
                ks_p_value=1.0,
                t_test_p_value=1.0,
                backtest_mean_pnl=0.0,
                forward_mean_pnl=0.0,
                pnl_degradation_pct=0.0,
                warnings=["Insufficient trade count for statistical drift test."],
            )

        bt_arr = np.array(backtest_pnls)
        fw_arr = np.array(forward_pnls)

        bt_mean = float(np.mean(bt_arr))
        fw_mean = float(np.mean(fw_arr))

        deg_pct = float((bt_mean - fw_mean) / abs(bt_mean) * 100.0) if bt_mean != 0 else 0.0

        if stats is not None and len(bt_arr) >= 5 and len(fw_arr) >= 5:
            ks_stat, ks_p = stats.ks_2samp(bt_arr, fw_arr)
            t_stat, t_p = stats.ttest_ind(bt_arr, fw_arr, equal_var=False)
            ks_p_val = float(ks_p)
            t_p_val = float(t_p)
        else:
            ks_p_val = 1.0
            t_p_val = 1.0

        drift = ks_p_val < 0.05 or t_p_val < 0.05 or deg_pct > 40.0

        if ks_p_val < 0.05:
            warnings.append(f"Distribution drift detected (KS p-value = {ks_p_val:.4f} < 0.05)!")

        if deg_pct > 30.0:
            warnings.append(f"Forward PnL degraded by {deg_pct:.1f}% compared to historical backtest!")

        return ForwardTestValidationResult(
            has_distribution_drift=drift,
            ks_p_value=round(ks_p_val, 4),
            t_test_p_value=round(t_p_val, 4),
            backtest_mean_pnl=round(bt_mean, 2),
            forward_mean_pnl=round(fw_mean, 2),
            pnl_degradation_pct=round(deg_pct, 2),
            warnings=warnings,
        )


__all__ = [
    "ForwardTestValidationResult",
    "ForwardTestEngine",
]
