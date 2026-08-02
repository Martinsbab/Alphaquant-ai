"""
AlphaQuant AI - Machine Learning Model Registry

Manages model metadata registry, versions, lifecycle stages (STAGING, PRODUCTION, ARCHIVED), and artifact tracking.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Dict, List, Optional
import logging

from alphaquant.shared.kernel.utils import generate_id

logger = logging.getLogger(__name__)


class ModelStage(str, Enum):
    """Lifecycle stages for ML models."""
    DRAFT = "DRAFT"
    STAGING = "STAGING"
    PRODUCTION = "PRODUCTION"
    ARCHIVED = "ARCHIVED"


@dataclass
class ModelMetadata:
    """Metadata container for registered ML models."""

    name: str
    version: str
    model_type: str
    artifact_path: str
    features: List[str]
    metrics: Dict[str, float]
    stage: ModelStage = ModelStage.STAGING
    id: str = field(default_factory=generate_id)
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


class ModelRegistry:
    """
    Registry for managing machine learning model versions and lifecycle transitions.
    """

    def __init__(self) -> None:
        self.registry: Dict[str, ModelMetadata] = {}

    def register_model(
        self,
        name: str,
        version: str,
        model_type: str,
        artifact_path: str,
        features: List[str],
        metrics: Dict[str, float],
        stage: ModelStage = ModelStage.STAGING,
    ) -> ModelMetadata:
        """
        Register a new trained model artifact.

        Args:
            name: Model name.
            version: Semantic version string.
            model_type: Classifier model type string.
            artifact_path: Local filesystem path to saved model file.
            features: List of input feature names.
            metrics: Evaluation metrics dictionary.
            stage: Initial lifecycle stage.

        Returns:
            ModelMetadata container instance.
        """
        metadata = ModelMetadata(
            name=name,
            version=version,
            model_type=model_type,
            artifact_path=artifact_path,
            features=features,
            metrics=metrics,
            stage=stage,
        )
        self.registry[metadata.id] = metadata
        logger.info(f"Registered model '{name}' (v{version}) with ID '{metadata.id}' in stage {stage.value}")
        return metadata

    def transition_stage(self, model_id: str, new_stage: ModelStage) -> Optional[ModelMetadata]:
        """Transition model to a new lifecycle stage (e.g. STAGING -> PRODUCTION)."""
        metadata = self.registry.get(model_id)
        if metadata:
            metadata.stage = new_stage
            logger.info(f"Transitioned model '{metadata.name}' (ID: {model_id}) to {new_stage.value}")
            return metadata
        return None

    def get_production_model(self, name: str) -> Optional[ModelMetadata]:
        """Get current PRODUCTION model metadata for a given model name."""
        matches = [m for m in self.registry.values() if m.name == name and m.stage == ModelStage.PRODUCTION]
        if matches:
            # Return most recently created production model
            return sorted(matches, key=lambda x: x.created_at, reverse=True)[0]
        return None

    def list_models(self) -> List[ModelMetadata]:
        """List all registered models."""
        return list(self.registry.values())


__all__ = [
    "ModelStage",
    "ModelMetadata",
    "ModelRegistry",
]
