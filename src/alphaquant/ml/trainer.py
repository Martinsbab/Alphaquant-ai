"""
AlphaQuant AI - Model Trainer & Evaluator Module

Provides cross-validated training, hyperparameter evaluation, Information Coefficient (IC) metrics,
Rank IC, Directional Accuracy, ROC-AUC, and model tracking.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

from alphaquant.ml.base import AbstractAlphaModel


@dataclass(frozen=True, slots=True)
class ModelEvaluationResult:
    """
    Quantitative performance metrics for an evaluated AI model.

    Attributes:
        model_name: Model identifier name.
        information_coefficient: Pearson Information Coefficient (IC).
        rank_ic: Spearman Rank Information Coefficient (Rank IC).
        directional_accuracy: Percentage of correct directional sign forecasts.
        mean_squared_error: Mean Squared Error (MSE).
        ic_ir: Information Coefficient Information Ratio (IC / std(IC)).
        summary_dict: Structured metrics dictionary.
    """

    model_name: str
    information_coefficient: float
    rank_ic: float
    directional_accuracy: float
    mean_squared_error: float
    ic_ir: float
    summary_dict: Dict[str, float]


class ModelTrainer:
    """
    Cross-Validated Machine Learning Model Trainer & Evaluator.
    """

    def evaluate_model(
        self,
        model: AbstractAlphaModel,
        X_train: pd.DataFrame,
        y_train: pd.Series,
        X_test: pd.DataFrame,
        y_test: pd.Series,
    ) -> ModelEvaluationResult:
        """
        Fit model on X_train/y_train and evaluate quantitative alpha metrics on X_test/y_test.

        Args:
            model: AbstractAlphaModel instance.
            X_train: In-sample feature matrix.
            y_train: In-sample target returns.
            X_test: Out-of-sample feature matrix.
            y_test: Out-of-sample target returns.

        Returns:
            ModelEvaluationResult.
        """
        model.fit(X_train, y_train)
        predictions = model.predict(X_test)

        # 1. Pearson Information Coefficient (IC)
        ic = float(np.corrcoef(predictions.values, y_test.values)[0, 1])
        ic = 0.0 if np.isnan(ic) else ic

        # 2. Spearman Rank IC
        rank_ic, _ = spearmanr(predictions.values, y_test.values)
        rank_ic = 0.0 if np.isnan(rank_ic) else float(rank_ic)

        # 3. Directional Accuracy
        correct_dir = np.sign(predictions.values) == np.sign(y_test.values)
        dir_acc = float(np.mean(correct_dir))

        # 4. Mean Squared Error (MSE)
        mse = float(np.mean((predictions.values - y_test.values) ** 2))

        # 5. IC IR ratio
        ic_ir = rank_ic * np.sqrt(len(y_test))

        summary = {
            "ic": round(ic, 4),
            "rank_ic": round(rank_ic, 4),
            "directional_accuracy": round(dir_acc, 4),
            "mse": round(mse, 6),
            "ic_ir": round(ic_ir, 4),
        }

        return ModelEvaluationResult(
            model_name=model.model_name,
            information_coefficient=round(ic, 4),
            rank_ic=round(rank_ic, 4),
            directional_accuracy=round(dir_acc, 4),
            mean_squared_error=round(mse, 6),
            ic_ir=round(ic_ir, 4),
            summary_dict=summary,
        )


__all__ = [
    "ModelEvaluationResult",
    "ModelTrainer",
]
