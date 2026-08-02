"""
AlphaQuant AI - Strategy Research Laboratory Session Module

Provides the ResearchSession aggregate domain entity representing a workspace
scoped to a quantitative strategy hypothesis or project.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional

from alphaquant.domain.services.research.experiment import Experiment, ExperimentState
from alphaquant.shared.kernel.types import Timestamp, now_utc
from alphaquant.shared.kernel.utils import generate_id


@dataclass
class ResearchSession:
    """
    ResearchSession aggregate domain entity.

    Groups related strategy experiments under a unified research project scope.
    """

    name: str
    author: str
    description: str = ""
    id: str = field(default_factory=lambda: str(generate_id()))
    experiments: Dict[str, Experiment] = field(default_factory=dict)
    created_at: Timestamp = field(default_factory=lambda: Timestamp(now_utc()))
    updated_at: Timestamp = field(default_factory=lambda: Timestamp(now_utc()))

    def add_experiment(self, experiment: Experiment) -> None:
        """
        Add an experiment to the session.

        Args:
            experiment: Experiment entity.
        """
        if experiment.session_id != self.id:
            object.__setattr__(experiment, "session_id", self.id)

        self.experiments[experiment.id] = experiment
        self.updated_at = Timestamp(now_utc())

    def get_experiment(self, experiment_id: str) -> Optional[Experiment]:
        """
        Fetch an experiment by ID.

        Args:
            experiment_id: Experiment UUID string.

        Returns:
            Experiment entity or None.
        """
        return self.experiments.get(experiment_id)

    def list_experiments(self) -> List[Experiment]:
        """List all experiments in session."""
        return list(self.experiments.values())

    def get_best_experiment(self, primary_metric: str = "sharpe_ratio") -> Optional[Experiment]:
        """
        Retrieve the top performing completed experiment based on a target metric.

        Args:
            primary_metric: Metric attribute name (e.g. 'sharpe_ratio', 'cagr', 'total_return').

        Returns:
            Best Experiment or None if no completed experiments exist.
        """
        completed = [
            exp for exp in self.experiments.values()
            if exp.state == ExperimentState.COMPLETED and exp.result is not None
        ]
        if not completed:
            return None

        return max(
            completed,
            key=lambda exp: getattr(exp.result, primary_metric, getattr(exp.result.metrics_dict, primary_metric, -float("inf"))),
        )


__all__ = [
    "ResearchSession",
]
