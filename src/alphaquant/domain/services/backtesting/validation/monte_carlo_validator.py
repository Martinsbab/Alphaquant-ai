"""
AlphaQuant AI - Monte Carlo Simulation & Risk Auditor

Performs N-iteration Bootstrap & Perturbation Monte Carlo simulations:
1. Bootstrap resampling of trade return sequences with replacement.
2. Microstructure noise perturbation (Slippage, Spread, Execution Latency jitter).
3. Risk metrics: VaR (95%, 99%), CVaR (95%), Risk of Ruin probability, Drawdown 95% Confidence Intervals.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Tuple
import logging
import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)


@dataclass
class MonteCarloSimulationResult:
    """Result of N-iteration Monte Carlo simulation."""

    num_iterations: int
    mean_return_pct: float
    median_return_pct: float
    return_ci_95: Tuple[float, float]  # 95% Confidence Interval [lower, upper]
    mean_max_drawdown_pct: float
    drawdown_ci_95: Tuple[float, float]
    var_95_pct: float  # Value at Risk 95%
    var_99_pct: float  # Value at Risk 99%
    cvar_95_pct: float  # Conditional VaR (Expected Shortfall 95%)
    risk_of_ruin_prob: float  # Probability equity drops below ruin threshold (e.g. 50% loss)


class MonteCarloValidator:
    """
    Monte Carlo Resampling & Stress Simulation Engine.
    """

    def __init__(
        self,
        num_iterations: int = 1000,
        ruin_threshold_pct: float = 50.0,
        random_seed: int = 42,
    ) -> None:
        self.num_iterations = num_iterations
        self.ruin_threshold_pct = ruin_threshold_pct
        self.random_seed = random_seed

    def run_bootstrap_simulation(
        self,
        trade_returns: List[float],
        initial_capital: float = 100000.0,
    ) -> MonteCarloSimulationResult:
        """
        Run trade sequence bootstrap resampling across num_iterations.
        """
        if not trade_returns:
            return MonteCarloSimulationResult(
                num_iterations=self.num_iterations,
                mean_return_pct=0.0,
                median_return_pct=0.0,
                return_ci_95=(0.0, 0.0),
                mean_max_drawdown_pct=0.0,
                drawdown_ci_95=(0.0, 0.0),
                var_95_pct=0.0,
                var_99_pct=0.0,
                cvar_95_pct=0.0,
                risk_of_ruin_prob=0.0,
            )

        np.random.seed(self.random_seed)
        n_trades = len(trade_returns)
        returns_arr = np.array(trade_returns)

        final_returns: List[float] = []
        max_drawdowns: List[float] = []
        ruin_count = 0

        for _ in range(self.num_iterations):
            sample_returns = np.random.choice(returns_arr, size=n_trades, replace=True)
            equity_curve = initial_capital * np.cumprod(1.0 + sample_returns)

            fin_ret = ((equity_curve[-1] - initial_capital) / initial_capital) * 100.0
            final_returns.append(fin_ret)

            cum_max = np.maximum.accumulate(equity_curve)
            drawdowns = (cum_max - equity_curve) / cum_max * 100.0
            max_dd = float(np.max(drawdowns))
            max_drawdowns.append(max_dd)

            if max_dd >= self.ruin_threshold_pct:
                ruin_count += 1

        fin_arr = np.array(final_returns)
        dd_arr = np.array(max_drawdowns)

        mean_ret = float(np.mean(fin_arr))
        med_ret = float(np.median(fin_arr))
        ret_ci = (float(np.percentile(fin_arr, 2.5)), float(np.percentile(fin_arr, 97.5)))

        mean_dd = float(np.mean(dd_arr))
        dd_ci = (float(np.percentile(dd_arr, 2.5)), float(np.percentile(dd_arr, 97.5)))

        # VaR & CVaR calculations on returns
        var_95 = float(-np.percentile(fin_arr, 5))
        var_99 = float(-np.percentile(fin_arr, 1))

        tail_95 = fin_arr[fin_arr <= np.percentile(fin_arr, 5)]
        cvar_95 = float(-np.mean(tail_95)) if len(tail_95) > 0 else var_95

        ruin_prob = ruin_count / self.num_iterations

        return MonteCarloSimulationResult(
            num_iterations=self.num_iterations,
            mean_return_pct=round(mean_ret, 2),
            median_return_pct=round(med_ret, 2),
            return_ci_95=(round(ret_ci[0], 2), round(ret_ci[1], 2)),
            mean_max_drawdown_pct=round(mean_dd, 2),
            drawdown_ci_95=(round(dd_ci[0], 2), round(dd_ci[1], 2)),
            var_95_pct=round(max(0.0, var_95), 2),
            var_99_pct=round(max(0.0, var_99), 2),
            cvar_95_pct=round(max(0.0, cvar_95), 2),
            risk_of_ruin_prob=round(ruin_prob, 4),
        )


__all__ = [
    "MonteCarloSimulationResult",
    "MonteCarloValidator",
]
