"""
AlphaQuant AI - Model Monitor Module

Monitors ML model predictions, real-time accuracy, confusion matrix, F1 score, and confidence distribution.
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from datetime import datetime, timezone
import numpy as np
from typing import Dict, List, Optional


@dataclass
class ModelPerformanceSummary:
    """ML Model performance tracking summary."""

    model_id: str
    total_predictions: int
    accuracy_pct: float
    precision_pct: float
    recall_pct: float
    f1_score: float
    true_positives: int
    false_positives: int
    true_negatives: int
    false_negatives: int
    avg_prediction_probability: float


class ModelMonitor:
    """
    Real-Time AI Model Performance & Prediction Quality Monitor.
    """

    def __init__(self, model_id: str = "XGBoost_v1", capacity: int = 5000) -> None:
        self.model_id = model_id
        self.predictions: deque[Dict[str, float]] = deque(maxlen=capacity)

    def record_prediction_outcome(
        self,
        predicted_direction: int,
        actual_direction: int,
        probability: float,
    ) -> None:
        """
        Record prediction and realized market directional outcome.
        """
        self.predictions.append({
            "pred": float(predicted_direction),
            "actual": float(actual_direction),
            "prob": float(probability),
        })

    def get_summary(self) -> ModelPerformanceSummary:
        """Compute rolling accuracy, F1 score, and confusion matrix metrics."""
        if not self.predictions:
            return ModelPerformanceSummary(
                self.model_id, 0, 0.0, 0.0, 0.0, 0.0, 0, 0, 0, 0, 0.0
            )

        tp = fp = tn = fn = 0
        probs: List[float] = []

        for item in self.predictions:
            pred = item["pred"]
            act = item["actual"]
            probs.append(item["prob"])

            if pred > 0 and act > 0:
                tp += 1
            elif pred > 0 and act <= 0:
                fp += 1
            elif pred <= 0 and act <= 0:
                tn += 1
            elif pred <= 0 and act > 0:
                fn += 1

        tot = len(self.predictions)
        acc = (tp + tn) / tot * 100.0 if tot > 0 else 0.0
        prec = (tp / (tp + fp) * 100.0) if (tp + fp) > 0 else 0.0
        rec = (tp / (tp + fn) * 100.0) if (tp + fn) > 0 else 0.0
        f1 = (2 * prec * rec / (prec + rec)) / 100.0 if (prec + rec) > 0 else 0.0
        avg_p = float(np.mean(probs)) if probs else 0.0

        return ModelPerformanceSummary(
            model_id=self.model_id,
            total_predictions=tot,
            accuracy_pct=round(acc, 2),
            precision_pct=round(prec, 2),
            recall_pct=round(rec, 2),
            f1_score=round(f1, 4),
            true_positives=tp,
            false_positives=fp,
            true_negatives=tn,
            false_negatives=fn,
            avg_prediction_probability=round(avg_p, 4),
        )


__all__ = ["ModelPerformanceSummary", "ModelMonitor"]
