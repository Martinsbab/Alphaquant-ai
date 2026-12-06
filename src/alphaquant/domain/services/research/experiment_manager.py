"""
AlphaQuant AI - Research Experiment Manager Module

Provides high-level experiment lifecycle management, tagging, filtering,
search query execution, top performance ranking, and dataset export matrices.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

import pandas as pd

from alphaquant.domain.services.research.dataset_manager import DatasetManager, DatasetVersion
from alphaquant.domain.services.research.experiment import (
    Experiment,
    ExperimentResult,
    ExperimentState,
)
from alphaquant.domain.services.research.metadata import (
    AbstractMetadataRepository,
    SQLiteMetadataRepository,
)


@dataclass(frozen=True, slots=True)
class ExperimentFilter:
    """
    Search filter query parameters for experiment lookup.

    Attributes:
        strategy_name: Optional strategy name filter.
        state: Optional ExperimentState filter.
        tags: Optional tags matching list.
        min_sharpe: Minimum Sharpe ratio threshold.
        max_drawdown_limit: Maximum acceptable drawdown.
    """

    strategy_name: Optional[str] = None
    state: Optional[ExperimentState] = None
    tags: Optional[List[str]] = None
    min_sharpe: Optional[float] = None
    max_drawdown_limit: Optional[float] = None


class ExperimentManager:
    """
    Research Experiment Management Service.
    """

    def __init__(
        self,
        metadata_repo: Optional[AbstractMetadataRepository] = None,
        dataset_manager: Optional[DatasetManager] = None,
    ) -> None:
        self.metadata_repo = metadata_repo or SQLiteMetadataRepository()
        self.dataset_manager = dataset_manager or DatasetManager()
        self._experiments: Dict[str, Experiment] = {}

    def register_experiment(self, experiment: Experiment) -> None:
        """Register experiment entity in manager memory and repository."""
        self._experiments[experiment.id] = experiment

    def get_experiment(self, experiment_id: str) -> Optional[Experiment]:
        """Fetch experiment entity by ID."""
        return self._experiments.get(experiment_id)

    def list_experiments(self) -> List[Experiment]:
        """List all managed experiment entities."""
        return list(self._experiments.values())

    def filter_experiments(self, criteria: ExperimentFilter) -> List[Experiment]:
        """
        Search and filter experiment runs based on criteria.

        Args:
            criteria: ExperimentFilter parameters.

        Returns:
            List of matching Experiment entities.
        """
        results = []
        for exp in self._experiments.values():
            if criteria.strategy_name and exp.strategy_name != criteria.strategy_name:
                continue
            if criteria.state and exp.state != criteria.state:
                continue
            if criteria.tags and not set(criteria.tags).issubset(set(exp.tags)):
                continue
            if exp.result:
                if criteria.min_sharpe is not None and exp.result.sharpe_ratio < criteria.min_sharpe:
                    continue
                if criteria.max_drawdown_limit is not None and exp.result.max_drawdown < criteria.max_drawdown_limit:
                    continue
            results.append(exp)

        return results

    def get_top_experiments(
        self,
        metric: str = "sharpe_ratio",
        top_k: int = 5,
    ) -> List[Experiment]:
        """
        Rank and return top_k experiments sorted by given metric.

        Args:
            metric: Target metric name ('sharpe_ratio', 'cagr', 'win_rate').
            top_k: Number of top experiments to return.

        Returns:
            Sorted list of top Experiment entities.
        """
        completed = [e for e in self._experiments.values() if e.state == ExperimentState.COMPLETED and e.result]
        sorted_exps = sorted(
            completed,
            key=lambda e: getattr(e.result, metric, 0.0) if e.result else 0.0,
            reverse=True,
        )
        return sorted_exps[:top_k]

    def export_summary_dataframe(self) -> pd.DataFrame:
        """Export summary pandas DataFrame matrix of all registered experiments."""
        records = []
        for exp in self._experiments.values():
            rec = {
                "experiment_id": exp.id,
                "strategy_name": exp.strategy_name,
                "state": exp.state.name,
                "dataset_version": exp.dataset_version.name,
                "random_seed": exp.random_seed,
                "created_at": exp.metadata.created_at,
            }
            if exp.result:
                rec.update(exp.result.to_dict())
            records.append(rec)

        return pd.DataFrame(records)


__all__ = [
    "ExperimentFilter",
    "ExperimentManager",
]
