"""
Unit tests for Monte Carlo Simulation module.
"""

from decimal import Decimal
import pytest
import pandas as pd
import numpy as np

from alphaquant.domain.services.research.monte_carlo import (
    MonteCarloConfig,
    MonteCarloResult,
    MonteCarloSimulator,
    SimulationMethod,
)


@pytest.fixture
def sample_returns():
    dates = pd.date_range("2023-01-01", periods=100, freq="D")
    rng = np.random.default_rng(seed=42)
    # Generate 100 daily returns with positive drift
    returns = pd.Series(rng.normal(loc=0.001, scale=0.015, size=100), index=dates)
    return returns


def test_monte_carlo_bootstrap_1000_simulations(sample_returns):
    simulator = MonteCarloSimulator()
    config = MonteCarloConfig(
        num_simulations=1000,
        method=SimulationMethod.BOOTSTRAP,
        random_seed=42,
    )

    result = simulator.run_simulation(sample_returns, config)

    assert isinstance(result, MonteCarloResult)
    assert result.simulated_equity_curves.shape == (101, 1000)
    assert len(result.median_equity_curve) == 101
    assert 0.95 in result.confidence_bands
    assert "lower" in result.confidence_bands[0.95]
    assert "upper" in result.confidence_bands[0.95]


def test_monte_carlo_shuffle(sample_returns):
    simulator = MonteCarloSimulator()
    config = MonteCarloConfig(
        num_simulations=500,
        method=SimulationMethod.SHUFFLE,
        random_seed=42,
    )

    result = simulator.run_simulation(sample_returns, config)

    assert result.simulated_equity_curves.shape == (101, 500)
    assert "mean_return" in result.expected_return_stats
    assert "worst_case_mdd" in result.max_drawdown_stats


def test_risk_of_ruin_and_new_highs(sample_returns):
    simulator = MonteCarloSimulator()
    config = MonteCarloConfig(
        num_simulations=500,
        method=SimulationMethod.BOOTSTRAP,
        ruin_threshold_pct=0.10,  # 10% loss = ruin
        target_return_pct=0.05,   # 5% gain = new high
        random_seed=42,
    )

    result = simulator.run_simulation(sample_returns, config)

    assert 0.0 <= result.risk_of_ruin_prob <= 1.0
    assert 0.0 <= result.prob_new_highs <= 1.0
