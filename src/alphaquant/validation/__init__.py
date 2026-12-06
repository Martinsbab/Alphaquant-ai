"""
AlphaQuant AI - Validation Laboratory Package

Module containing institutional validation methods:
- Walk-forward optimization and out-of-sample testing
- Monte Carlo simulations (trade reshuffling & return bootstrapping)
- Parameter sensitivity analysis & robustness testing
- Stress testing & regime stability analysis
- Data leakage detection & Probability of Backtest Overfitting (PBO / DSR)
- Forward testing evaluation & drift detection
- Automated validation reports & gatekeeping exit criterion
"""

from alphaquant.validation.models import (
    ValidationConfig,
    ValidationResult,
    ValidationStatus,
    WalkForwardMetrics,
    MonteCarloMetrics,
    SensitivityMetrics,
    StressTestMetrics,
    OverfittingMetrics,
    ForwardTestMetrics,
)

__all__ = [
    "ValidationConfig",
    "ValidationResult",
    "ValidationStatus",
    "WalkForwardMetrics",
    "MonteCarloMetrics",
    "SensitivityMetrics",
    "StressTestMetrics",
    "OverfittingMetrics",
    "ForwardTestMetrics",
]
