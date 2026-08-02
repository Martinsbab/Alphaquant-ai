"""
AlphaQuant AI - Machine Learning Prediction Engine

Executes model predictions over input feature DataFrames, producing class predictions, probability distributions, and confidence scores.
"""

from __future__ import annotations

from typing import Any
import logging
import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)


class PredictionEngine:
    """
    Prediction engine for trained quantitative machine learning models.
    """

    def predict(self, model: Any, X: pd.DataFrame) -> pd.DataFrame:
        """
        Execute model predictions on feature DataFrame X.

        Args:
            model: Fitted scikit-learn model.
            X: Input feature matrix DataFrame.

        Returns:
            DataFrame containing 'prediction', 'probability', 'confidence_score'.
        """
        if X.empty:
            raise ValueError("Input feature DataFrame X is empty")

        preds = model.predict(X)

        if hasattr(model, "predict_proba"):
            probs = model.predict_proba(X)
            # Max class probability as confidence score
            if probs.shape[1] >= 2:
                prob_pos = probs[:, 1]
                confidence = np.max(probs, axis=1)
            else:
                prob_pos = probs[:, 0]
                confidence = prob_pos
        else:
            prob_pos = preds.astype(float)
            confidence = np.ones(len(preds))

        res_df = pd.DataFrame(
            {
                "prediction": preds,
                "probability": prob_pos,
                "confidence_score": confidence,
            },
            index=X.index,
        )

        return res_df


__all__ = ["PredictionEngine"]
