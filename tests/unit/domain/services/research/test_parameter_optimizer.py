"""
Unit tests for Strategy Parameter Optimizer module.
"""

from decimal import Decimal
import pytest
import pandas as pd
import numpy as np

from alphaquant.domain.services.research.parameter_optimizer import (
    OptimizationConfig,
    OptimizationMethod,
    OptimizationResult,
    ParameterSpec,
    ParameterType,
    StrategyParameterOptimizer,
)


def test_optuna_tpe_optimization():
    optimizer = StrategyParameterOptimizer()

    def dummy_objective(params: dict) -> float:
        # Objective function: maximum at fast=10, slow=30
        fast = params["fast_period"]
        slow = params["slow_period"]
        return float(-((fast - 10) ** 2 + (slow - 30) ** 2))

    param_specs = [
        ParameterSpec("fast_period", ParameterType.INT, low=5, high=20),
        ParameterSpec("slow_period", ParameterType.INT, low=20, high=50),
    ]

    config = OptimizationConfig(
        n_trials=20,
        method=OptimizationMethod.OPTUNA_TPE,
        random_seed=42,
    )

    result = optimizer.optimize(dummy_objective, param_specs, config)

    assert isinstance(result, OptimizationResult)
    assert "fast_period" in result.best_parameters
    assert "slow_period" in result.best_parameters
    assert result.n_trials_completed == 20
    assert len(result.trial_history_df) == 20


def test_grid_search_optimization():
    optimizer = StrategyParameterOptimizer()

    def dummy_objective(params: dict) -> float:
        return float(params["param_a"] * params["param_b"])

    param_specs = [
        ParameterSpec("param_a", ParameterType.INT, low=1, high=3),
        ParameterSpec("param_b", ParameterType.INT, low=10, high=30, step=10),
    ]

    config = OptimizationConfig(
        n_trials=10,
        method=OptimizationMethod.GRID_SEARCH,
    )

    result = optimizer.optimize(dummy_objective, param_specs, config)

    assert result.best_parameters == {"param_a": 3, "param_b": 30}
    assert result.best_value == 90.0
    assert len(result.trial_history_df) == 9  # 3 * 3 combinations


def test_random_search_optimization():
    optimizer = StrategyParameterOptimizer()

    def dummy_objective(params: dict) -> float:
        return float(-abs(params["lr"] - 0.01))

    param_specs = [
        ParameterSpec("lr", ParameterType.FLOAT, low=0.001, high=0.1),
    ]

    config = OptimizationConfig(
        n_trials=15,
        method=OptimizationMethod.RANDOM_SEARCH,
        random_seed=42,
    )

    result = optimizer.optimize(dummy_objective, param_specs, config)

    assert result.n_trials_completed == 15
    assert len(result.trial_history_df) == 15
