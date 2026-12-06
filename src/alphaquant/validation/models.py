"""
AlphaQuant AI - Validation Laboratory Core Models

Defines validation configurations, thresholds, and result data structures
enforcing strict exit criteria before strategy paper trading or execution.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional
import pandas as pd


class ValidationStatus(str, Enum):
    PASSED = "PASSED"
    FAILED = "FAILED"
    WARNING = "WARNING"
    INCONCLUSIVE = "INCONCLUSIVE"


@dataclass
class ValidationConfig:
    """
    Validation Laboratory threshold configuration.
    Controls passing criteria required before a strategy enters paper trading.
    """

    min_oos_sharpe: float = 1.0
    min_walk_forward_efficiency: float = 0.50  # OOS Sharpe / IS Sharpe ratio >= 50%
    max_monte_carlo_drawdown_95: float = 0.25   # 95th percentile Max Drawdown <= 25%
    max_parameter_sensitivity_drop: float = 0.30 # Sharpe drop under neighbor parameters <= 30%
    max_pbo: float = 0.25                       # Probability of Backtest Overfitting <= 25%
    min_deflated_sharpe_ratio: float = 0.95     # DSR p-value / confidence >= 95%
    max_data_leakage_score: float = 0.0         # Absolute zero data leakage allowed
    min_regime_stability_score: float = 0.60    # Strategy must be stable across >= 60% of market regimes


@dataclass
class WalkForwardMetrics:
    is_sharpe_mean: float
    oos_sharpe_mean: float
    walk_forward_efficiency: float  # OOS Sharpe / IS Sharpe ratio
    num_windows: int
    passed: bool
    window_details: List[Dict[str, Any]] = field(default_factory=list)


@dataclass
class MonteCarloMetrics:
    median_sharpe: float
    median_drawdown: float
    drawdown_95_percentile: float
    return_5_percentile: float
    ruin_probability: float  # Probability of >50% loss
    num_simulations: int
    passed: bool


@dataclass
class SensitivityMetrics:
    baseline_sharpe: float
    neighbor_mean_sharpe: float
    neighbor_min_sharpe: float
    max_degradation: float  # % drop from baseline
    parameter_stability_index: float
    passed: bool
    parameter_grid_results: List[Dict[str, Any]] = field(default_factory=list)


@dataclass
class StressTestMetrics:
    baseline_sharpe: float
    worst_regime_sharpe: float
    worst_scenario_drawdown: float
    regime_stability_score: float
    passed: bool
    scenario_results: Dict[str, float] = field(default_factory=dict)


@dataclass
class OverfittingMetrics:
    deflated_sharpe_ratio: float
    pbo_probability: float  # Probability of Backtest Overfitting
    data_leakage_detected: bool
    passed: bool
    leakage_details: List[str] = field(default_factory=list)


@dataclass
class ForwardTestMetrics:
    backtest_sharpe: float
    paper_sharpe: float
    tracking_error: float
    sharpe_degradation: float
    drift_detected: bool
    passed: bool


@dataclass
class ValidationResult:
    """
    Comprehensive Validation Result produced by the Validation Suite.
    Enforces exit criteria for strategy deployment.
    """

    strategy_id: str
    timestamp: str
    overall_status: ValidationStatus
    walk_forward: Optional[WalkForwardMetrics] = None
    monte_carlo: Optional[MonteCarloMetrics] = None
    sensitivity: Optional[SensitivityMetrics] = None
    stress_test: Optional[StressTestMetrics] = None
    overfitting: Optional[OverfittingMetrics] = None
    forward_test: Optional[ForwardTestMetrics] = None
    summary_reasons: List[str] = field(default_factory=list)

    @property
    def passed(self) -> bool:
        return self.overall_status == ValidationStatus.PASSED
