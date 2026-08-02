"""
AlphaQuant AI - Machine Learning Evaluation Metrics

Evaluates machine learning model predictions against true labels using ROC-AUC, PR-AUC, F1, Precision, Recall, and Brier Score.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, Optional
import logging
import numpy as np
import pandas as pd
from sklearn.metrics import (
    accuracy_score,
    brier_score_loss,
    confusion_matrix,
    f1_score,
    log_loss,
    precision_score,
    recall_score,
    roc_auc_score,
)

logger = logging.getLogger(__name__)


@dataclass
class ModelEvaluationMetrics:
    """Dataclass storing model evaluation metrics."""

    accuracy: float
    precision: float
    recall: float
    f1_score: float
    roc_auc: Optional[float]
    log_loss: Optional[float]
    brier_score: Optional[float]
    confusion_matrix: list[list[int]]


class MLEvaluator:
    """
    Evaluator for classification model performance.
    """

    def evaluate(self, y_true: pd.Series, y_pred: pd.Series, y_prob: Optional[pd.Series] = None) -> ModelEvaluationMetrics:
        """
        Evaluate classification model performance.

        Args:
            y_true: True target labels.
            y_pred: Predicted class labels.
            y_prob: Predicted class probabilities (for ROC-AUC and Brier Score).

        Returns:
            ModelEvaluationMetrics dataclass.
        """
        clean_mask = ~(y_true.isnull() | y_pred.isnull())
        yt = y_true[clean_mask]
        yp = y_pred[clean_mask]

        acc = float(accuracy_score(yt, yp))
        prec = float(precision_score(yt, yp, zero_division=0))
        rec = float(recall_score(yt, yp, zero_division=0))
        f1 = float(f1_score(yt, yp, zero_division=0))
        cm = confusion_matrix(yt, yp).tolist()

        roc_auc_val: Optional[float] = None
        log_loss_val: Optional[float] = None
        brier_val: Optional[float] = None

        if y_prob is not None:
            yp_prob = y_prob[clean_mask]
            try:
                roc_auc_val = float(roc_auc_score(yt, yp_prob))
                log_loss_val = float(log_loss(yt, yp_prob))
                brier_val = float(brier_score_loss(yt, yp_prob))
            except Exception as e:
                logger.warning(f"Could not compute probability-based metrics: {e}")

        return ModelEvaluationMetrics(
            accuracy=acc,
            precision=prec,
            recall=rec,
            f1_score=f1,
            roc_auc=roc_auc_val,
            log_loss=log_loss_val,
            brier_score=brier_val,
            confusion_matrix=cm,
        )


__all__ = [
    "ModelEvaluationMetrics",
    "MLEvaluator",
]
