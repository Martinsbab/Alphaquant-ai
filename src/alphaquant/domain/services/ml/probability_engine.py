"""
AlphaQuant AI - Machine Learning Probability Engine

Calibrates raw model class probabilities and maps probability thresholds into trading signals.
"""

from __future__ import annotations

from typing import Any

from typing import Optional, Tuple
import logging
import numpy as np
import pandas as pd
from sklearn.calibration import CalibratedClassifierCV

logger = logging.getLogger(__name__)


class ProbabilityEngine:
    """
    Probability Engine calibrating model probabilities and generating trading signals.

    Attributes:
        buy_threshold: Probability threshold above which a BUY signal is triggered (default: 0.60).
        sell_threshold: Probability threshold below which a SELL signal is triggered (default: 0.40).
    """

    def __init__(self, buy_threshold: float = 0.60, sell_threshold: float = 0.40) -> None:
        if buy_threshold <= sell_threshold:
            raise ValueError(f"buy_threshold ({buy_threshold}) must be strictly greater than sell_threshold ({sell_threshold})")
        self.buy_threshold = buy_threshold
        self.sell_threshold = sell_threshold

    def calibrate_model(self, base_model: Any, X_val: pd.DataFrame, y_val: pd.Series, method: str = "sigmoid") -> Any:
        """
        Calibrate raw model probabilities using Platt Scaling (sigmoid) or Isotonic Regression.

        Args:
            base_model: Fitted base classifier.
            X_val: Validation features.
            y_val: Validation target labels.
            method: Calibration method ('sigmoid' or 'isotonic').

        Returns:
            CalibratedClassifierCV model.
        """
        calibrated = CalibratedClassifierCV(estimator=base_model, method=method, cv="prefit")
        calibrated.fit(X_val, y_val)
        logger.info(f"Calibrated model probabilities using method '{method}'")
        return calibrated

    def generate_signal_from_probability(self, prob_series: pd.Series) -> pd.DataFrame:
        """
        Map probability series into quantitative trading signal decisions and confidence metrics.

        Args:
            prob_series: Pandas Series containing class 1 probabilities.

        Returns:
            DataFrame containing 'signal' ('BUY', 'SELL', 'HOLD'), 'probability', and 'signal_strength'.
        """
        signals = np.full(len(prob_series), "HOLD", dtype=object)

        buy_mask = prob_series >= self.buy_threshold
        sell_mask = prob_series <= self.sell_threshold

        signals[buy_mask] = "BUY"
        signals[sell_mask] = "SELL"

        # Calculate normalized signal strength relative to 0.5 center line
        signal_strength = np.abs(prob_series.values - 0.5) * 2.0

        res_df = pd.DataFrame(
            {
                "signal": signals,
                "probability": prob_series.values,
                "signal_strength": signal_strength,
            },
            index=prob_series.index,
        )

        return res_df


__all__ = ["ProbabilityEngine"]
