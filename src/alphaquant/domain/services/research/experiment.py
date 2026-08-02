"""
AlphaQuant AI - Strategy Research Laboratory Experiment Module

Defines the Experiment aggregate domain entity, experiment status enum,
performance results container, and metric computation interfaces.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from enum import Enum, auto
from typing import Any, Dict, List, Optional
import uuid

import numpy as np
import pandas as pd

from alphaquant.domain.services.research.dataset_manager import DatasetVersion
from alphaquant.domain.services.research.metadata import ExperimentMetadata
from alphaquant.shared.kernel.types import Timestamp, now_utc
from alphaquant.shared.kernel.utils import generate_id, round_price


class ExperimentState(Enum):
    """Execution lifecycle state of a strategy research experiment."""

    CREATED = auto()
    RUNNING = auto()
    COMPLETED = auto()
    FAILED = auto()


@dataclass(frozen=True, slots=True)
class ExperimentResult:
    """
    Performance result container emitted by a completed research experiment run.

    Attributes:
        sharpe_ratio: Annualized Sharpe Ratio.
        cagr: Compound Annual Growth Rate.
        max_drawdown: Maximum peak-to-trough drawdown percentage.
        win_rate: Percentage of profitable trades.
        total_return: Total strategy cumulative return.
        volatility: Annualized return volatility.
        alpha: Jensen's Alpha relative to benchmark.
        beta: Market Beta.
        returns_series: Series of periodic returns.
        metrics_dict: Summary dictionary of all metrics.
    """

    sharpe_ratio: float
    cagr: float
    max_drawdown: float
    win_rate: float
    total_return: float
    volatility: float
    alpha: float = 0.0
    beta: float = 1.0
    returns_series: Optional[pd.Series] = None
    metrics_dict: Dict[str, float] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, float]:
        """Convert metrics to dictionary."""
        return {
            "sharpe_ratio": float(self.sharpe_ratio),
            "cagr": float(self.cagr),
            "max_drawdown": float(self.max_drawdown),
            "win_rate": float(self.win_rate),
            "total_return": float(self.total_return),
            "volatility": float(self.volatility),
            "alpha": float(self.alpha),
            "beta": float(self.beta),
            **self.metrics_dict,
        }


@dataclass
class Experiment:
    """
    Experiment aggregate domain root entity.

    Tracks hyperparameter configurations, dataset specifications, execution state,
    performance results, and reproducible metadata.
    """

    session_id: str
    strategy_name: str
    parameters: Dict[str, Any]
    dataset_version: DatasetVersion
    random_seed: int = 42
    tags: List[str] = field(default_factory=list)
    id: str = field(default_factory=lambda: str(generate_id()))
    state: ExperimentState = ExperimentState.CREATED
    result: Optional[ExperimentResult] = None
    error_message: Optional[str] = None
    metadata: ExperimentMetadata = field(init=False)
    created_at: Timestamp = field(default_factory=lambda: Timestamp(now_utc()))
    updated_at: Timestamp = field(default_factory=lambda: Timestamp(now_utc()))

    def __post_init__(self) -> None:
        """Construct reproducible ExperimentMetadata snapshot."""
        self.metadata = ExperimentMetadata.create(
            experiment_id=self.id,
            session_id=self.session_id,
            strategy_name=self.strategy_name,
            parameters=self.parameters,
            dataset_name=self.dataset_version.name,
            dataset_hash=self.dataset_version.content_hash,
            random_seed=self.random_seed,
            tags=self.tags,
        )

    def start(self) -> None:
        """Transition state to RUNNING."""
        if self.state != ExperimentState.CREATED:
            raise ValueError(f"Cannot start experiment in state {self.state.name}")
        self.state = ExperimentState.RUNNING
        self.updated_at = Timestamp(now_utc())

    def complete(self, result: ExperimentResult) -> None:
        """
        Complete experiment and store performance results.

        Args:
            result: ExperimentResult container.
        """
        if self.state != ExperimentState.RUNNING:
            raise ValueError(f"Cannot complete experiment in state {self.state.name}")
        self.result = result
        self.state = ExperimentState.COMPLETED
        self.updated_at = Timestamp(now_utc())

    def fail(self, reason: str) -> None:
        """
        Mark experiment as FAILED.

        Args:
            reason: Failure error details.
        """
        self.error_message = reason
        self.state = ExperimentState.FAILED
        self.updated_at = Timestamp(now_utc())


__all__ = [
    "ExperimentState",
    "ExperimentResult",
    "Experiment",
]
