"""
AlphaQuant AI - Machine Learning Training Pipeline

Orchestrates classification model training, cross-validation, and hyperparameter fitting.
"""

from __future__ import annotations

from typing import Any, Dict, Optional, Tuple
import logging
import pandas as pd
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression

logger = logging.getLogger(__name__)


class MLTrainingPipeline:
    """
    Machine Learning training pipeline for quantitative classification models.
    """

    def __init__(self, model_type: str = "random_forest", model_params: Optional[Dict[str, Any]] = None) -> None:
        self.model_type = model_type.lower()
        self.model_params = model_params or {}

    def _create_model(self, random_state: int = 42) -> Any:
        """Instantiate classifier based on configured model_type."""
        if self.model_type in ("rf", "random_forest"):
            params = {"n_estimators": 100, "random_state": random_state, "n_jobs": -1, **self.model_params}
            return RandomForestClassifier(**params)
        elif self.model_type in ("gb", "gradient_boosting"):
            params = {"n_estimators": 100, "random_state": random_state, **self.model_params}
            return GradientBoostingClassifier(**params)
        elif self.model_type in ("lr", "logistic_regression"):
            params = {"max_iter": 1000, "random_state": random_state, **self.model_params}
            return LogisticRegression(**params)
        else:
            raise ValueError(f"Unsupported model_type: '{self.model_type}'")

    def fit(self, X_train: pd.DataFrame, y_train: pd.Series, random_state: int = 42) -> Any:
        """
        Fit model on training feature matrix X and target y.

        Args:
            X_train: Training feature DataFrame.
            y_train: Training target label Series.
            random_state: Random state seed.

        Returns:
            Fitted scikit-learn model object.
        """
        if X_train.empty or len(y_train) == 0:
            raise ValueError("Training dataset is empty")

        clean_mask = ~(X_train.isnull().any(axis=1) | y_train.isnull())
        X_clean = X_train[clean_mask]
        y_clean = y_train[clean_mask]

        model = self._create_model(random_state=random_state)
        model.fit(X_clean, y_clean)
        logger.info(f"Fitted model '{self.model_type}' on {len(X_clean)} samples with {len(X_clean.columns)} features")
        return model


__all__ = ["MLTrainingPipeline"]
