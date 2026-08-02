"""
AlphaQuant AI - Strategy Research Laboratory Metadata Module

Provides value objects, comparison DTOs, repository interfaces, and SQLite persistence
for reproducible quantitative strategy research experiments.
"""

from __future__ import annotations

import hashlib
import json
import sqlite3
from abc import ABC, abstractmethod
from dataclasses import asdict, dataclass, field
from datetime import datetime
from decimal import Decimal
from typing import Any, Dict, List, Optional
import uuid

from alphaquant.shared.kernel.types import Timestamp, now_utc
from alphaquant.shared.kernel.utils import generate_id


@dataclass(frozen=True, slots=True)
class ExperimentMetadata:
    """
    Immutable reproducible metadata for a quantitative strategy research run.

    Attributes:
        experiment_id: Unique UUID identifier.
        session_id: Parent research session UUID.
        strategy_name: Name of strategy model under evaluation.
        parameters: Dict of hyper-parameters and strategy inputs.
        dataset_name: Name of target dataset.
        dataset_hash: SHA256 content hash of dataset snapshot.
        random_seed: Random seed for deterministic reproducibility.
        python_version: Python runtime version.
        reproducibility_checksum: SHA256 checksum computed from parameters, seed, and dataset hash.
        created_at: Execution timestamp.
        duration_seconds: Runtime duration in seconds.
        tags: Categorical metadata tags.
    """

    experiment_id: str
    session_id: str
    strategy_name: str
    parameters: Dict[str, Any]
    dataset_name: str
    dataset_hash: str
    random_seed: int
    python_version: str = "3.12"
    reproducibility_checksum: str = ""
    created_at: str = field(default_factory=lambda: now_utc().isoformat())
    duration_seconds: float = 0.0
    tags: List[str] = field(default_factory=list)

    @classmethod
    def create(
        cls,
        experiment_id: str,
        session_id: str,
        strategy_name: str,
        parameters: Dict[str, Any],
        dataset_name: str,
        dataset_hash: str,
        random_seed: int = 42,
        tags: Optional[List[str]] = None,
    ) -> ExperimentMetadata:
        """
        Factory method to construct metadata and compute its deterministic reproducibility checksum.
        """
        param_str = json.dumps(parameters, sort_keys=True)
        checksum_payload = f"{strategy_name}:{param_str}:{dataset_hash}:{random_seed}"
        checksum = hashlib.sha256(checksum_payload.encode("utf-8")).hexdigest()

        return ExperimentMetadata(
            experiment_id=experiment_id,
            session_id=session_id,
            strategy_name=strategy_name,
            parameters=parameters,
            dataset_name=dataset_name,
            dataset_hash=dataset_hash,
            random_seed=random_seed,
            reproducibility_checksum=checksum,
            tags=tags or [],
        )


@dataclass(frozen=True, slots=True)
class ExperimentComparison:
    """
    Comparison matrix comparing parameters and performance metrics across multiple experiments.

    Attributes:
        experiment_ids: List of evaluated experiment UUIDs.
        metrics_matrix: Dictionary mapping metric name to list of values per experiment.
        parameter_diffs: Dictionary mapping parameter key to values across experiments.
        best_experiment_id: ID of top performing experiment based on primary metric.
    """

    experiment_ids: List[str]
    metrics_matrix: Dict[str, List[Any]]
    parameter_diffs: Dict[str, List[Any]]
    best_experiment_id: Optional[str] = None


class AbstractMetadataRepository(ABC):
    """Abstract Repository interface for research experiment metadata persistence."""

    @abstractmethod
    def save_metadata(self, metadata: ExperimentMetadata, metrics: Dict[str, float]) -> None:
        """Save experiment metadata and evaluation metrics."""
        ...

    @abstractmethod
    def get_metadata(self, experiment_id: str) -> Optional[ExperimentMetadata]:
        """Fetch experiment metadata by UUID."""
        ...

    @abstractmethod
    def get_metrics(self, experiment_id: str) -> Dict[str, float]:
        """Fetch evaluation metrics for experiment by UUID."""
        ...

    @abstractmethod
    def list_experiments(
        self,
        strategy_name: Optional[str] = None,
        session_id: Optional[str] = None,
    ) -> List[ExperimentMetadata]:
        """List experiments matching optional search filters."""
        ...

    @abstractmethod
    def delete_experiment(self, experiment_id: str) -> bool:
        """Delete experiment record."""
        ...


class SQLiteMetadataRepository(AbstractMetadataRepository):
    """
    SQLite database implementation of AbstractMetadataRepository.

    Stores research experiment metadata, hyperparameters, and performance metrics.
    """

    def __init__(self, db_path: str = ":memory:") -> None:
        self.db_path = db_path
        if db_path == ":memory:":
            self._persistent_conn: Optional[sqlite3.Connection] = sqlite3.connect(":memory:", check_same_thread=False)
            self._persistent_conn.row_factory = sqlite3.Row
        else:
            self._persistent_conn = None
        self._init_db()

    def _get_connection(self) -> sqlite3.Connection:
        if self._persistent_conn is not None:
            return self._persistent_conn
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        """Initialize SQLite database tables."""
        conn = self._get_connection()
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS research_experiments (
                experiment_id TEXT PRIMARY KEY,
                session_id TEXT NOT NULL,
                strategy_name TEXT NOT NULL,
                parameters_json TEXT NOT NULL,
                dataset_name TEXT NOT NULL,
                dataset_hash TEXT NOT NULL,
                random_seed INTEGER NOT NULL,
                python_version TEXT NOT NULL,
                reproducibility_checksum TEXT NOT NULL,
                created_at TEXT NOT NULL,
                duration_seconds REAL NOT NULL,
                tags_json TEXT NOT NULL,
                metrics_json TEXT NOT NULL
            )
            """
        )
        conn.commit()
        if self._persistent_conn is None:
            conn.close()

    def save_metadata(self, metadata: ExperimentMetadata, metrics: Dict[str, float]) -> None:
        """Save or update experiment metadata and metrics in SQLite."""
        conn = self._get_connection()
        conn.execute(
            """
            INSERT OR REPLACE INTO research_experiments (
                experiment_id, session_id, strategy_name, parameters_json,
                dataset_name, dataset_hash, random_seed, python_version,
                reproducibility_checksum, created_at, duration_seconds, tags_json, metrics_json
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                metadata.experiment_id,
                metadata.session_id,
                metadata.strategy_name,
                json.dumps(metadata.parameters),
                metadata.dataset_name,
                metadata.dataset_hash,
                metadata.random_seed,
                metadata.python_version,
                metadata.reproducibility_checksum,
                metadata.created_at,
                metadata.duration_seconds,
                json.dumps(metadata.tags),
                json.dumps(metrics),
            ),
        )
        conn.commit()
        if self._persistent_conn is None:
            conn.close()

    def get_metadata(self, experiment_id: str) -> Optional[ExperimentMetadata]:
        """Fetch ExperimentMetadata by experiment_id."""
        conn = self._get_connection()
        cur = conn.execute(
            "SELECT * FROM research_experiments WHERE experiment_id = ?",
            (experiment_id,),
        )
        row = cur.fetchone()
        if row is None:
            if self._persistent_conn is None:
                conn.close()
            return None

        result = ExperimentMetadata(
            experiment_id=row["experiment_id"],
            session_id=row["session_id"],
            strategy_name=row["strategy_name"],
            parameters=json.loads(row["parameters_json"]),
            dataset_name=row["dataset_name"],
            dataset_hash=row["dataset_hash"],
            random_seed=row["random_seed"],
            python_version=row["python_version"],
            reproducibility_checksum=row["reproducibility_checksum"],
            created_at=row["created_at"],
            duration_seconds=row["duration_seconds"],
            tags=json.loads(row["tags_json"]),
        )
        if self._persistent_conn is None:
            conn.close()
        return result

    def get_metrics(self, experiment_id: str) -> Dict[str, float]:
        """Fetch evaluation metrics dict by experiment_id."""
        conn = self._get_connection()
        cur = conn.execute(
            "SELECT metrics_json FROM research_experiments WHERE experiment_id = ?",
            (experiment_id,),
        )
        row = cur.fetchone()
        if row is None:
            if self._persistent_conn is None:
                conn.close()
            return {}
        metrics = json.loads(row["metrics_json"])
        if self._persistent_conn is None:
            conn.close()
        return metrics

    def list_experiments(
        self,
        strategy_name: Optional[str] = None,
        session_id: Optional[str] = None,
    ) -> List[ExperimentMetadata]:
        """List experiments filtered by strategy_name or session_id."""
        conn = self._get_connection()
        query = "SELECT * FROM research_experiments WHERE 1=1"
        params: List[Any] = []
        if strategy_name:
            query += " AND strategy_name = ?"
            params.append(strategy_name)
        if session_id:
            query += " AND session_id = ?"
            params.append(session_id)

        query += " ORDER BY created_at DESC"
        cur = conn.execute(query, params)

        results: List[ExperimentMetadata] = []
        for row in cur.fetchall():
            results.append(
                ExperimentMetadata(
                    experiment_id=row["experiment_id"],
                    session_id=row["session_id"],
                    strategy_name=row["strategy_name"],
                    parameters=json.loads(row["parameters_json"]),
                    dataset_name=row["dataset_name"],
                    dataset_hash=row["dataset_hash"],
                    random_seed=row["random_seed"],
                    python_version=row["python_version"],
                    reproducibility_checksum=row["reproducibility_checksum"],
                    created_at=row["created_at"],
                    duration_seconds=row["duration_seconds"],
                    tags=json.loads(row["tags_json"]),
                )
            )
        if self._persistent_conn is None:
            conn.close()
        return results

    def delete_experiment(self, experiment_id: str) -> bool:
        """Delete an experiment from SQLite by experiment_id."""
        conn = self._get_connection()
        cur = conn.execute(
            "DELETE FROM research_experiments WHERE experiment_id = ?",
            (experiment_id,),
        )
        conn.commit()
        deleted = cur.rowcount > 0
        if self._persistent_conn is None:
            conn.close()
        return deleted


__all__ = [
    "ExperimentMetadata",
    "ExperimentComparison",
    "AbstractMetadataRepository",
    "SQLiteMetadataRepository",
]
