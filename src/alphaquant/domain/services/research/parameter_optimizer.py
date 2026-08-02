"""
AlphaQuant AI - Strategy Parameter Optimizer Module

Provides hyperparameter optimization algorithms: Optuna TPE, Bayesian Optimization,
Random Search, Grid Search, Early Stopping Pruning, Parallel Trial Execution,
Trial History Persistence, and Study Resumption via SQLite storage.
"""

from __future__ import annotations

import itertools
import json
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from enum import Enum, auto
from typing import Any, Callable, Dict, List, Optional, Tuple, Union

import numpy as np
import pandas as pd

try:
    import optuna
    from optuna.pruners import MedianPruner
    from optuna.samplers import RandomSampler, TPESampler
    OPTUNA_AVAILABLE = True
except ImportError:
    OPTUNA_AVAILABLE = False


class OptimizationMethod(Enum):
    """Hyperparameter search optimization strategy."""

    OPTUNA_TPE = auto()
    BAYESIAN = auto()
    RANDOM_SEARCH = auto()
    GRID_SEARCH = auto()


class ParameterType(Enum):
    """Parameter data type classification."""

    INT = auto()
    FLOAT = auto()
    CATEGORICAL = auto()


@dataclass(frozen=True, slots=True)
class ParameterSpec:
    """
    Specification for a single strategy hyperparameter search space boundary.

    Attributes:
        name: Parameter variable name.
        param_type: ParameterType (INT, FLOAT, CATEGORICAL).
        low: Minimum numeric bound (for INT / FLOAT).
        high: Maximum numeric bound (for INT / FLOAT).
        choices: Category options list (for CATEGORICAL).
        step: Step increment (optional).
        log: True to sample on logarithmic scale.
    """

    name: str
    param_type: ParameterType
    low: Optional[Union[int, float]] = None
    high: Optional[Union[int, float]] = None
    choices: Optional[List[Any]] = None
    step: Optional[Union[int, float]] = None
    log: bool = False


@dataclass(frozen=True, slots=True)
class OptimizationConfig:
    """
    Configuration for hyperparameter optimization search.

    Attributes:
        n_trials: Number of optimization trials to evaluate.
        method: OptimizationMethod search algorithm.
        n_jobs: Number of parallel trial workers (1 for single thread).
        early_stopping_patience: Number of trials without improvement to trigger early stopping.
        direction: Target optimization direction ('maximize' or 'minimize').
        db_storage_url: SQLite connection string for persistent study resumption (e.g. 'sqlite:///study.db').
        study_name: Unique study name identifier.
        random_seed: Optional seed for reproducibility.
    """

    n_trials: int = 50
    method: OptimizationMethod = OptimizationMethod.OPTUNA_TPE
    n_jobs: int = 1
    early_stopping_patience: Optional[int] = 15
    direction: str = "maximize"
    db_storage_url: Optional[str] = None
    study_name: str = "alphaquant_parameter_search"
    random_seed: Optional[int] = None


@dataclass(frozen=True, slots=True)
class OptimizationResult:
    """
    Output summary of completed hyperparameter optimization run.

    Attributes:
        best_parameters: Dict of optimal parameter values found.
        best_value: Best objective score achieved (e.g. Sharpe ratio).
        trial_history_df: DataFrame containing all trial parameter values and objective scores.
        n_trials_completed: Total completed trial count.
        duration_seconds: Optimization execution runtime in seconds.
        study_name: Target study name identifier.
    """

    best_parameters: Dict[str, Any]
    best_value: float
    trial_history_df: pd.DataFrame
    n_trials_completed: int
    duration_seconds: float
    study_name: str

    def save_best_parameters(self, file_path: str) -> None:
        """Save best parameter configuration to JSON file."""
        with open(file_path, "w") as f:
            json.dump({"best_value": self.best_value, "best_parameters": self.best_parameters}, f, indent=2)


class StrategyParameterOptimizer:
    """
    Strategy Hyperparameter Optimization Service.

    Supports Optuna TPE, Bayesian Optimization, Random Search, Grid Search,
    Parallel Trials, Early Stopping, and SQLite Study Resumption.
    """

    def optimize(
        self,
        objective_fn: Callable[[Dict[str, Any]], float],
        param_specs: List[ParameterSpec],
        config: Optional[OptimizationConfig] = None,
    ) -> OptimizationResult:
        """
        Execute hyperparameter optimization search.

        Args:
            objective_fn: Objective function receiving parameter dict and returning scalar score (e.g. Sharpe).
            param_specs: List of ParameterSpec space specifications.
            config: Optional OptimizationConfig settings.

        Returns:
            OptimizationResult.
        """
        cfg = config or OptimizationConfig()
        start_time = time.perf_counter()

        if OPTUNA_AVAILABLE and cfg.method in (OptimizationMethod.OPTUNA_TPE, OptimizationMethod.BAYESIAN):
            return self._run_optuna_optimization(objective_fn, param_specs, cfg, start_time)

        if cfg.method == OptimizationMethod.GRID_SEARCH:
            return self._run_grid_search(objective_fn, param_specs, cfg, start_time)

        # Default fallback to Random Search
        return self._run_random_search(objective_fn, param_specs, cfg, start_time)

    def _run_optuna_optimization(
        self,
        objective_fn: Callable[[Dict[str, Any]], float],
        param_specs: List[ParameterSpec],
        cfg: OptimizationConfig,
        start_time: float,
    ) -> OptimizationResult:
        """Execute Optuna TPE / Bayesian optimization with optional SQLite study resumption."""
        sampler = TPESampler(seed=cfg.random_seed)
        pruner = MedianPruner(n_startup_trials=5, n_warmup_steps=10)

        storage = cfg.db_storage_url
        study = optuna.create_study(
            study_name=cfg.study_name,
            direction=cfg.direction,
            sampler=sampler,
            pruner=pruner,
            storage=storage,
            load_if_exists=True,
        )

        def optuna_objective(trial: optuna.Trial) -> float:
            params: Dict[str, Any] = {}
            for spec in param_specs:
                if spec.param_type == ParameterType.INT:
                    params[spec.name] = trial.suggest_int(
                        spec.name, int(spec.low or 0), int(spec.high or 100), log=spec.log
                    )
                elif spec.param_type == ParameterType.FLOAT:
                    params[spec.name] = trial.suggest_float(
                        spec.name, float(spec.low or 0.0), float(spec.high or 1.0), log=spec.log
                    )
                elif spec.param_type == ParameterType.CATEGORICAL:
                    choices = spec.choices or []
                    params[spec.name] = trial.suggest_categorical(spec.name, choices)

            val = objective_fn(params)
            return val

        # Callback for early stopping patience
        class EarlyStoppingCallback:
            def __init__(self, patience: int, direction: str) -> None:
                self.patience = patience
                self.direction = direction
                self.best_val = -float("inf") if direction == "maximize" else float("inf")
                self.no_improve_count = 0

            def __call__(self, study: optuna.Study, trial: optuna.FrozenTrial) -> None:
                if trial.value is None:
                    return
                val = trial.value
                improved = (val > self.best_val) if self.direction == "maximize" else (val < self.best_val)
                if improved:
                    self.best_val = val
                    self.no_improve_count = 0
                else:
                    self.no_improve_count += 1
                    if self.no_improve_count >= self.patience:
                        study.stop()

        callbacks = []
        if cfg.early_stopping_patience:
            callbacks.append(EarlyStoppingCallback(cfg.early_stopping_patience, cfg.direction))

        study.optimize(
            optuna_objective,
            n_trials=cfg.n_trials,
            n_jobs=cfg.n_jobs,
            callbacks=callbacks,
        )

        trials_data = []
        for t in study.trials:
            if t.value is not None:
                row = {"trial_id": t.number, "value": t.value, **t.params}
                trials_data.append(row)

        history_df = pd.DataFrame(trials_data)
        duration = time.perf_counter() - start_time

        return OptimizationResult(
            best_parameters=study.best_params,
            best_value=float(study.best_value),
            trial_history_df=history_df,
            n_trials_completed=len(study.trials),
            duration_seconds=round(duration, 4),
            study_name=cfg.study_name,
        )

    def _run_grid_search(
        self,
        objective_fn: Callable[[Dict[str, Any]], float],
        param_specs: List[ParameterSpec],
        cfg: OptimizationConfig,
        start_time: float,
    ) -> OptimizationResult:
        """Execute Grid Search over parameter spec combinations."""
        param_grid: Dict[str, List[Any]] = {}

        for spec in param_specs:
            if spec.param_type == ParameterType.CATEGORICAL and spec.choices:
                param_grid[spec.name] = spec.choices
            elif spec.param_type == ParameterType.INT:
                low = int(spec.low or 0)
                high = int(spec.high or 10)
                step = int(spec.step or 1)
                param_grid[spec.name] = list(range(low, high + 1, step))
            elif spec.param_type == ParameterType.FLOAT:
                low = float(spec.low or 0.0)
                high = float(spec.high or 1.0)
                param_grid[spec.name] = list(np.linspace(low, high, 5))

        keys = list(param_grid.keys())
        combinations = [dict(zip(keys, v)) for v in itertools.product(*param_grid.values())]
        combinations = combinations[: cfg.n_trials]

        history: List[Dict[str, Any]] = []
        best_val = -float("inf") if cfg.direction == "maximize" else float("inf")
        best_params: Dict[str, Any] = {}

        for idx, params in enumerate(combinations):
            val = objective_fn(params)
            history.append({"trial_id": idx, "value": val, **params})

            improved = (val > best_val) if cfg.direction == "maximize" else (val < best_val)
            if improved:
                best_val = val
                best_params = params

        history_df = pd.DataFrame(history)
        duration = time.perf_counter() - start_time

        return OptimizationResult(
            best_parameters=best_params,
            best_value=best_val,
            trial_history_df=history_df,
            n_trials_completed=len(combinations),
            duration_seconds=round(duration, 4),
            study_name=cfg.study_name,
        )

    def _run_random_search(
        self,
        objective_fn: Callable[[Dict[str, Any]], float],
        param_specs: List[ParameterSpec],
        cfg: OptimizationConfig,
        start_time: float,
    ) -> OptimizationResult:
        """Execute Random Search across parameter spaces."""
        rng = np.random.default_rng(seed=cfg.random_seed)
        history: List[Dict[str, Any]] = []

        best_val = -float("inf") if cfg.direction == "maximize" else float("inf")
        best_params: Dict[str, Any] = {}

        for trial_id in range(cfg.n_trials):
            params: Dict[str, Any] = {}
            for spec in param_specs:
                if spec.param_type == ParameterType.INT:
                    params[spec.name] = int(rng.integers(int(spec.low or 0), int(spec.high or 100) + 1))
                elif spec.param_type == ParameterType.FLOAT:
                    params[spec.name] = float(rng.uniform(float(spec.low or 0.0), float(spec.high or 1.0)))
                elif spec.param_type == ParameterType.CATEGORICAL and spec.choices:
                    params[spec.name] = rng.choice(spec.choices)

            val = objective_fn(params)
            history.append({"trial_id": trial_id, "value": val, **params})

            improved = (val > best_val) if cfg.direction == "maximize" else (val < best_val)
            if improved:
                best_val = val
                best_params = params

        history_df = pd.DataFrame(history)
        duration = time.perf_counter() - start_time

        return OptimizationResult(
            best_parameters=best_params,
            best_value=best_val,
            trial_history_df=history_df,
            n_trials_completed=cfg.n_trials,
            duration_seconds=round(duration, 4),
            study_name=cfg.study_name,
        )


__all__ = [
    "OptimizationMethod",
    "ParameterType",
    "ParameterSpec",
    "OptimizationConfig",
    "OptimizationResult",
    "StrategyParameterOptimizer",
]
