"""
AlphaQuant AI - Monte Carlo Simulation Module

Provides high-performance stochastic Monte Carlo simulations (1000+ runs) using random trade reshuffling,
bootstrap sampling with replacement, equity curve projection, confidence bands, maximum drawdown
distributions, expected return distributions, Risk of Ruin, and Probability of New Highs.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from enum import Enum, auto
from typing import Dict, List, Optional, Tuple

import numpy as np
import pandas as pd


class SimulationMethod(Enum):
    """Monte Carlo resampling method."""

    SHUFFLE = auto()      # Permutation without replacement
    BOOTSTRAP = auto()    # Resampling with replacement
    PARAMETRIC = auto()   # Normal distribution sampling based on mean/std


@dataclass(frozen=True, slots=True)
class MonteCarloConfig:
    """
    Configuration parameters for Monte Carlo stochastic simulation.

    Attributes:
        num_simulations: Number of stochastic paths (default 1000).
        method: Resampling method (BOOTSTRAP, SHUFFLE, PARAMETRIC).
        initial_capital: Initial portfolio starting capital (default 100,000.0).
        ruin_threshold_pct: Portfolio loss percentage triggering ruin (e.g. 0.50 = 50% drawdown).
        target_return_pct: Target profit gain percentage to evaluate probability of new highs (e.g. 0.20 = 20%).
        confidence_levels: List of confidence levels for percentile bands (e.g. [0.90, 0.95, 0.99]).
        random_seed: Optional seed for deterministic reproducibility.
    """

    num_simulations: int = 1000
    method: SimulationMethod = SimulationMethod.BOOTSTRAP
    initial_capital: float = 100000.0
    ruin_threshold_pct: float = 0.50
    target_return_pct: float = 0.20
    confidence_levels: List[float] = field(default_factory=lambda: [0.90, 0.95, 0.99])
    random_seed: Optional[int] = None


@dataclass(frozen=True, slots=True)
class MonteCarloResult:
    """
    Visualization-ready Monte Carlo simulation output summary.

    Attributes:
        simulated_equity_curves: DataFrame containing equity curves for all simulation paths (shape: [steps, num_simulations]).
        median_equity_curve: Series of median equity trajectory over time.
        confidence_bands: Dict mapping confidence level to lower and upper quantile equity Series.
        expected_return_stats: Dict containing mean, median, std, 5th/95th percentiles, VaR 95%, CVaR 95%.
        max_drawdown_stats: Dict containing mean, median, 5th/95th percentiles, and worst-case drawdown.
        risk_of_ruin_prob: Estimated probability of portfolio equity breaching ruin threshold (0.0 to 1.0).
        prob_new_highs: Estimated probability of portfolio equity reaching target high (0.0 to 1.0).
        simulation_duration_seconds: Runtime execution duration in seconds.
    """

    simulated_equity_curves: pd.DataFrame
    median_equity_curve: pd.Series
    confidence_bands: Dict[float, Dict[str, pd.Series]]
    expected_return_stats: Dict[str, float]
    max_drawdown_stats: Dict[str, float]
    risk_of_ruin_prob: float
    prob_new_highs: float
    simulation_duration_seconds: float


class MonteCarloSimulator:
    """
    Monte Carlo Simulation Engine for quantitative strategy stress testing.
    """

    def run_simulation(
        self,
        returns: pd.Series,
        config: Optional[MonteCarloConfig] = None,
    ) -> MonteCarloResult:
        """
        Run 1000+ stochastic Monte Carlo simulations over strategy return series.

        Args:
            returns: pandas Series of historical trade or daily returns.
            config: Optional MonteCarloConfig parameters.

        Returns:
            MonteCarloResult container with statistical distributions and visualization equity curves.
        """
        if returns.empty:
            raise ValueError("Cannot execute Monte Carlo simulation on empty returns series.")

        cfg = config or MonteCarloConfig()
        if cfg.num_simulations < 10:
            raise ValueError("num_simulations must be at least 10.")

        start_time = time.perf_counter()
        rng = np.random.default_rng(seed=cfg.random_seed)

        ret_values = returns.dropna().values
        num_steps = len(ret_values)
        num_sims = cfg.num_simulations

        # Matrix of simulated return paths [num_steps, num_sims]
        sim_returns = np.zeros((num_steps, num_sims))

        if cfg.method == SimulationMethod.BOOTSTRAP:
            # Resampling with replacement
            indices = rng.integers(0, num_steps, size=(num_steps, num_sims))
            sim_returns = ret_values[indices]
        elif cfg.method == SimulationMethod.SHUFFLE:
            # Permutation without replacement per simulation path
            for col in range(num_sims):
                sim_returns[:, col] = rng.permutation(ret_values)
        elif cfg.method == SimulationMethod.PARAMETRIC:
            mean = np.mean(ret_values)
            std = np.std(ret_values)
            sim_returns = rng.normal(loc=mean, scale=std, size=(num_steps, num_sims))

        # Compute cumulative equity curves across all simulation paths
        # cumulative_equity = initial_capital * prod(1 + r_t)
        growth_factors = 1.0 + sim_returns
        cum_growth = np.cumprod(growth_factors, axis=0)

        # Prepend initial capital row at t=0
        initial_row = np.full((1, num_sims), cfg.initial_capital)
        equity_matrix = np.vstack([initial_row, cfg.initial_capital * cum_growth])

        # Construct DataFrame indexed by steps or dates
        if isinstance(returns.index, pd.DatetimeIndex):
            time_idx = [returns.index[0] - pd.Timedelta(days=1)] + list(returns.index)
        else:
            time_idx = list(range(num_steps + 1))

        sim_df = pd.DataFrame(
            equity_matrix,
            index=time_idx,
            columns=[f"Sim_{i+1}" for i in range(num_sims)],
        )

        # 1. Median Equity Curve
        median_curve = sim_df.median(axis=1)

        # 2. Confidence Bands (90%, 95%, 99%)
        confidence_bands: Dict[float, Dict[str, pd.Series]] = {}
        for alpha in cfg.confidence_levels:
            lower_q = (1.0 - alpha) / 2.0
            upper_q = 1.0 - lower_q
            confidence_bands[alpha] = {
                "lower": sim_df.quantile(lower_q, axis=1),
                "upper": sim_df.quantile(upper_q, axis=1),
            }

        # 3. Expected Return Distribution Stats
        final_equity_values = equity_matrix[-1, :]
        total_returns = (final_equity_values - cfg.initial_capital) / cfg.initial_capital

        sorted_returns = np.sort(total_returns)
        var_95_idx = int(0.05 * num_sims)
        var_95 = float(-sorted_returns[var_95_idx])
        cvar_95 = float(-np.mean(sorted_returns[:var_95_idx])) if var_95_idx > 0 else var_95

        expected_return_stats = {
            "mean_return": float(np.mean(total_returns)),
            "median_return": float(np.median(total_returns)),
            "std_return": float(np.std(total_returns)),
            "percentile_5": float(np.percentile(total_returns, 5)),
            "percentile_95": float(np.percentile(total_returns, 95)),
            "var_95": round(var_95, 4),
            "cvar_95": round(cvar_95, 4),
        }

        # 4. Maximum Drawdown Distribution
        # Calculate peak and drawdown for each simulation path
        peaks = np.maximum.accumulate(equity_matrix, axis=0)
        drawdowns = (equity_matrix - peaks) / peaks
        max_drawdowns = np.min(drawdowns, axis=0)  # Negative values

        max_drawdown_stats = {
            "mean_mdd": float(np.mean(max_drawdowns)),
            "median_mdd": float(np.median(max_drawdowns)),
            "percentile_5": float(np.percentile(max_drawdowns, 5)),  # 5th percentile (milder)
            "percentile_95": float(np.percentile(max_drawdowns, 95)), # 95th percentile (severe)
            "worst_case_mdd": float(np.min(max_drawdowns)),
        }

        # 5. Risk of Ruin Calculation
        ruin_level = cfg.initial_capital * (1.0 - cfg.ruin_threshold_pct)
        # Check if min equity in path fell below ruin level
        min_equity_per_sim = np.min(equity_matrix, axis=0)
        ruin_count = np.sum(min_equity_per_sim <= ruin_level)
        risk_of_ruin_prob = float(ruin_count / num_sims)

        # 6. Probability of New Equity Highs Calculation
        target_level = cfg.initial_capital * (1.0 + cfg.target_return_pct)
        max_equity_per_sim = np.max(equity_matrix, axis=0)
        target_high_count = np.sum(max_equity_per_sim >= target_level)
        prob_new_highs = float(target_high_count / num_sims)

        duration = time.perf_counter() - start_time

        return MonteCarloResult(
            simulated_equity_curves=sim_df,
            median_equity_curve=median_curve,
            confidence_bands=confidence_bands,
            expected_return_stats=expected_return_stats,
            max_drawdown_stats=max_drawdown_stats,
            risk_of_ruin_prob=round(risk_of_ruin_prob, 4),
            prob_new_highs=round(prob_new_highs, 4),
            simulation_duration_seconds=round(duration, 4),
        )


__all__ = [
    "SimulationMethod",
    "MonteCarloConfig",
    "MonteCarloResult",
    "MonteCarloSimulator",
]
