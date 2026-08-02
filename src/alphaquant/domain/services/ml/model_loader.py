"""
AlphaQuant AI - Machine Learning Model Loader

Handles safe serialization and loading of trained models to/from disk using joblib.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any
import logging
import joblib

logger = logging.getLogger(__name__)


class ModelLoader:
    """
    Model Loader service for model serialization and deserialization.
    """

    def save_model(self, model: Any, filepath: str | Path) -> Path:
        """
        Serialize and save model object to disk using joblib.

        Args:
            model: Scikit-learn or ML model object.
            filepath: Destination file path.

        Returns:
            Resolved Path object.
        """
        path = Path(filepath)
        path.parent.mkdir(parents=True, exist_ok=True)

        joblib.dump(model, path)
        logger.info(f"Saved model artifact to {path.resolve()}")
        return path.resolve()

    def load_model(self, filepath: str | Path) -> Any:
        """
        Load serialized model object from disk.

        Args:
            filepath: Target file path.

        Returns:
            Deserialized ML model object.
        """
        path = Path(filepath)
        if not path.exists():
            raise FileNotFoundError(f"Model artifact file not found at {path}")

        model = joblib.load(path)
        logger.info(f"Loaded model artifact from {path.resolve()}")
        return model


__all__ = ["ModelLoader"]
