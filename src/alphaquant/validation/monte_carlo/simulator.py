"""
AlphaQuant AI - Monte Carlo Simulation Laboratory

Resamples and permutes return series and trade histories to generate thousands of
stochastic equity curves, quantifying tail risk, risk of ruin, and drawdown bounds.
"""

from __future__ import annotations

from typing import List, Optional
import numpy as np
import pandas as pd

from alphaquant.validation.models import MonteCarloMetrics, ValidationConfig


class MonteCarloSimulator:
    """
    Monte Carlo Resampling and Trade Permutation Simulator.
    """

    def __init__(
        self,
        config: Optional[ValidationConfig] = None,
        num_simulations: int = 1000,
        initial_capital: float = 100000.0,
    ) -> None:
        self.config = config or ValidationConfig()
        self.num_simulations = num_simulations
        self.initial_capital = initial_capital

    def _calc_max_drawdown(self, equity_curve: np.ndarray) -> float:
        peak = np.maximum.accumulate(equity_curve)
        drawdowns = (peak - equity_curve) / peak
        return float(np.max(drawdowns))

    def _calc_sharpe(self, returns: np.ndarray) -> float:
        std = np.std(returns)
        if std == 0:
            return 0.0
        return float(np.mean(returns) / std * np.sqrt(252))

    def simulate(self, returns: pd.Series) -> MonteCarloMetrics:
        """
        Executes Monte Carlo simulation on a return series via stationary bootstrapping.
        """
        if returns.empty or len(returns) < 10:
            return MonteCarloMetrics(
                median_sharpe=0.0,
                median_drawdown=0.0,
                drawdown_95_percentile=1.0,
                return_5_percentile=-1.0,
                ruin_probability=1.0,
                num_simulations=0,
                passed=False,
            )

        returns_arr = returns.values
        n_obs = len(returns_arr)

        np.random.seed(42)

        sharpes: List[float] = []
        max_drawdowns: List[float] = []
        final_returns: List[float] = []
        ruin_count = 0

        for _ in range(self.num_simulations):
            # Bootstrap returns with replacement
            sim_returns = np.random.choice(returns_arr, size=n_obs, replace=True)
            equity_curve = self.initial_capital * np.cumprod(1.0 + sim_returns)

            max_dd = self._calc_max_drawdown(equity_curve)
            sharpe = self._calc_sharpe(sim_returns)
            tot_ret = float((equity_curve[-1] - self.initial_capital) / self.initial_capital)

            sharpes.append(sharpe)
            max_drawdowns.append(max_dd)
            final_returns.append(tot_ret)

            # Check Risk of Ruin (> 50% capital drawdown)
            if max_dd >= 0.50:
                ruin_count += 1

        median_sharpe = float(np.median(sharpes))
        median_dd = float(np.median(max_drawdowns))
        dd_95_pct = float(np.percentile(max_drawdowns, 95))
        ret_5_pct = float(np.percentile(final_returns, 5))
        ruin_prob = float(ruin_count / self.num_simulations)

        passed = (
            dd_95_pct <= self.config.max_monte_carlo_drawdown_95
            and ruin_prob <= 0.05
        )

        return MonteCarloMetrics(
            median_sharpe=round(median_sharpe, 4),
            median_drawdown=round(median_dd, 4),
            drawdown_95_percentile=round(dd_95_pct, 4),
            return_5_percentile=round(ret_5_pct, 4),
            ruin_probability=round(ruin_prob, 4),
            num_simulations=self.num_simulations,
            passed=passed,
        )
