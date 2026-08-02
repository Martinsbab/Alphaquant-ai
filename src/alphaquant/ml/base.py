"""
AlphaQuant AI - Base ML & AI Model Interfaces

Defines standard abstract contracts for all quantitative machine learning
and artificial intelligence alpha prediction models.
"""

from __future__ import annotations

import joblib
from abc import ABC, abstractmethod
from typing import Any, Dict, Optional, Tuple, Union

import numpy as np
import pandas as pd


class AbstractAlphaModel(ABC):
    """
    Abstract Base Class contract for all quantitative machine learning models.
    """

    def __init__(self, model_name: str, config: Optional[Dict[str, Any]] = None) -> None:
        self.model_name = model_name
        self.config = config or {}
        self.is_fitted: bool = False

    @abstractmethod
    def fit(self, X: pd.DataFrame, y: pd.Series) -> AbstractAlphaModel:
        """
        Fit model on feature matrix X and target y.

        Args:
            X: Feature matrix DataFrame.
            y: Target label Series.

        Returns:
            Self instance.
        """
        pass

    @abstractmethod
    def predict(self, X: pd.DataFrame) -> pd.Series:
        """
        Predict return forecasts or directional signals.

        Args:
            X: Feature matrix DataFrame.

        Returns:
            pandas Series of predictions.
        """
        pass

    def predict_proba(self, X: pd.DataFrame) -> pd.DataFrame:
        """
        Predict class probabilities for classification models.

        Args:
            X: Feature matrix DataFrame.

        Returns:
            DataFrame of class probabilities.
        """
        preds = self.predict(X)
        probs = 1.0 / (1.0 + np.exp(-preds))
        return pd.DataFrame({"prob_down": 1.0 - probs, "prob_up": probs}, index=X.index)

    def save_model(self, file_path: str) -> None:
        """Serialize model state to disk using joblib."""
        if not self.is_fitted:
            raise RuntimeError(f"Cannot save un-fitted model: {self.model_name}")
        joblib.dump({"name": self.model_name, "config": self.config, "model": self}, file_path)

    @classmethod
    def load_model(cls, file_path: str) -> AbstractAlphaModel:
        """Deserialize model state from disk."""
        data = joblib.load(file_path)
        return data["model"]


__all__ = ["AbstractAlphaModel"]
