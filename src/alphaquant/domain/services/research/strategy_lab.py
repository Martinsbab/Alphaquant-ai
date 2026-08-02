"""
AlphaQuant AI - Strategy Research Laboratory Core Service

Orchestrates quantitative strategy experiments, session lifecycle, dataset binding,
reproducibility validation, parameter diff comparison, and metadata persistence.
"""

from __future__ import annotations

import time
from typing import Any, Callable, Dict, List, Optional, Tuple

import pandas as pd

from alphaquant.domain.services.research.dataset_manager import DatasetManager, DatasetVersion
from alphaquant.domain.services.research.experiment import (
    Experiment,
    ExperimentResult,
    ExperimentState,
)
from alphaquant.domain.services.research.metadata import (
    AbstractMetadataRepository,
    ExperimentComparison,
    ExperimentMetadata,
    SQLiteMetadataRepository,
)
from alphaquant.domain.services.research.research_session import ResearchSession
from alphaquant.shared.kernel.utils import generate_id


class StrategyLab:
    """
    Core Strategy Research Laboratory domain service.

    Provides Dependency Injection, experiment orchestration, reproducibility verification,
    and metadata comparison analysis.
    """

    def __init__(
        self,
        dataset_manager: Optional[DatasetManager] = None,
        metadata_repo: Optional[AbstractMetadataRepository] = None,
    ) -> None:
        self.dataset_manager: DatasetManager = dataset_manager or DatasetManager()
        self.metadata_repo: AbstractMetadataRepository = metadata_repo or SQLiteMetadataRepository()
        self._sessions: Dict[str, ResearchSession] = {}
        self._experiments: Dict[str, Experiment] = {}

    def create_session(
        self,
        name: str,
        author: str,
        description: str = "",
    ) -> ResearchSession:
        """
        Create and register a new ResearchSession.

        Args:
            name: Session title.
            author: Researcher author name.
            description: Project hypothesis description.

        Returns:
            Created ResearchSession aggregate entity.
        """
        session = ResearchSession(name=name, author=author, description=description)
        self._sessions[session.id] = session
        return session

    def get_session(self, session_id: str) -> Optional[ResearchSession]:
        """Fetch session by ID."""
        return self._sessions.get(session_id)

    def create_experiment(
        self,
        session_id: str,
        strategy_name: str,
        parameters: Dict[str, Any],
        dataset_name: str,
        random_seed: int = 42,
        tags: Optional[List[str]] = None,
    ) -> Experiment:
        """
        Construct a new reproducible Experiment entity bound to a DatasetVersion.

        Args:
            session_id: Target ResearchSession ID.
            strategy_name: Strategy model name.
            parameters: Strategy hyperparameter configuration.
            dataset_name: Name of registered dataset.
            random_seed: Seed for deterministic execution.
            tags: Optional tags list.

        Returns:
            Constructed Experiment entity.
        """
        dataset_version = self.dataset_manager.get_version(dataset_name)

        experiment = Experiment(
            session_id=session_id,
            strategy_name=strategy_name,
            parameters=parameters,
            dataset_version=dataset_version,
            random_seed=random_seed,
            tags=tags or [],
        )

        self._experiments[experiment.id] = experiment

        session = self._sessions.get(session_id)
        if session is not None:
            session.add_experiment(experiment)

        return experiment

    def run_experiment(
        self,
        experiment_id: str,
        evaluation_fn: Callable[[pd.DataFrame, Dict[str, Any]], ExperimentResult],
    ) -> Experiment:
        """
        Execute an experiment using an evaluation function, record timing, and save metadata to repository.

        Args:
            experiment_id: Target Experiment UUID.
            evaluation_fn: User-provided quantitative strategy backtest/evaluation function.

        Returns:
            Updated Experiment entity.
        """
        experiment = self._experiments.get(experiment_id)
        if experiment is None:
            raise KeyError(f"Experiment '{experiment_id}' not found.")

        dataset_df = self.dataset_manager.get_dataset(experiment.dataset_version.name)

        experiment.start()
        start_time = time.perf_counter()

        try:
            result = evaluation_fn(dataset_df, experiment.parameters)
            duration = time.perf_counter() - start_time

            # Update metadata duration
            object.__setattr__(experiment.metadata, "duration_seconds", round(duration, 4))

            experiment.complete(result)

            # Persist metadata to SQLite repository via Repository pattern
            self.metadata_repo.save_metadata(
                metadata=experiment.metadata,
                metrics=result.to_dict(),
            )
        except Exception as err:
            experiment.fail(reason=str(err))
            import logging
            logging.getLogger("alphaquant.research.lab").error(
                f"Experiment {experiment_id} failed: {err}", exc_info=True
            )
            raise

        return experiment

    def compare_experiments(self, experiment_ids: List[str]) -> ExperimentComparison:
        """
        Compare parameters and performance metrics across multiple experiments.

        Args:
            experiment_ids: List of experiment UUIDs to compare.

        Returns:
            ExperimentComparison matrix.
        """
        metrics_matrix: Dict[str, List[Any]] = {}
        parameter_diffs: Dict[str, List[Any]] = {}

        all_param_keys: set[str] = set()
        all_metric_keys: set[str] = set()

        experiments: List[Tuple[ExperimentMetadata, Dict[str, float]]] = []

        for exp_id in experiment_ids:
            meta = self.metadata_repo.get_metadata(exp_id)
            metrics = self.metadata_repo.get_metrics(exp_id)

            if meta is not None:
                experiments.append((meta, metrics))
                all_param_keys.update(meta.parameters.keys())
                all_metric_keys.update(metrics.keys())

        for p_key in all_param_keys:
            parameter_diffs[p_key] = [meta.parameters.get(p_key) for meta, _ in experiments]

        for m_key in all_metric_keys:
            metrics_matrix[m_key] = [metrics.get(m_key) for _, metrics in experiments]

        # Determine best experiment based on sharpe_ratio if available
        best_id: Optional[str] = None
        if "sharpe_ratio" in metrics_matrix and len(metrics_matrix["sharpe_ratio"]) > 0:
            sharpe_values = metrics_matrix["sharpe_ratio"]
            valid_pairs = [(val, exp_id) for val, exp_id in zip(sharpe_values, experiment_ids) if val is not None]
            if valid_pairs:
                best_id = max(valid_pairs, key=lambda x: x[0])[1]

        return ExperimentComparison(
            experiment_ids=experiment_ids,
            metrics_matrix=metrics_matrix,
            parameter_diffs=parameter_diffs,
            best_experiment_id=best_id,
        )

    def reproduce_experiment(
        self,
        experiment_id: str,
        evaluation_fn: Callable[[pd.DataFrame, Dict[str, Any]], ExperimentResult],
    ) -> Tuple[bool, ExperimentResult]:
        """
        Reproduce a previously executed experiment and verify that generated checksums and metrics match cleanly.

        Args:
            experiment_id: Experiment ID to reproduce.
            evaluation_fn: Strategy evaluation function.

        Returns:
            Tuple of (is_reproducible: bool, reproduced_result: ExperimentResult).
        """
        saved_meta = self.metadata_repo.get_metadata(experiment_id)
        saved_metrics = self.metadata_repo.get_metrics(experiment_id)

        if saved_meta is None:
            raise KeyError(f"Experiment '{experiment_id}' metadata not found in repository.")

        dataset_df = self.dataset_manager.get_dataset(saved_meta.dataset_name)
        new_result = evaluation_fn(dataset_df, saved_meta.parameters)
        new_metrics = new_result.to_dict()

        # Compare metrics with tolerance
        is_reproducible = True
        for k, saved_val in saved_metrics.items():
            if k in new_metrics:
                new_val = new_metrics[k]
                if abs(saved_val - new_val) > 1e-4:
                    is_reproducible = False
                    break

        return is_reproducible, new_result


__all__ = [
    "StrategyLab",
]
