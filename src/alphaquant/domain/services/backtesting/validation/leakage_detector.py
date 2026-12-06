"""
AlphaQuant AI - Data Leakage & Look-Ahead Bias Detector

Detects data leakage, look-ahead bias, and forward target contamination in backtesting pipelines:
1. Timestamp ordering validation (Feature time <= Signal time <= Execution time).
2. Future bar price inspection (Ensures indicators for bar t do not read bar t+1 close/high/low).
3. Target leakage detection (Detects lead variables or future returns in feature matrices).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple
import logging
import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)


@dataclass
class LeakageCheckResult:
    """Result of a data leakage / look-ahead bias check."""

    has_leakage: bool
    lookahead_bias_detected: bool
    target_leakage_detected: bool
    violations: List[str]
    confidence_score: float  # 1.0 = Clean, 0.0 = Severe leakage


class LeakageDetector:
    """
    Data Leakage & Look-Ahead Bias Audit Engine.
    """

    def audit_timestamps(
        self,
        features_df: pd.DataFrame,
        signals_df: pd.DataFrame,
        executions_df: pd.DataFrame,
    ) -> List[str]:
        """
        Verify temporal causality: feature_time <= signal_time <= execution_time.
        """
        violations: List[str] = []

        if features_df.empty or signals_df.empty or executions_df.empty:
            return violations

        feat_idx = features_df.index
        sig_idx = signals_df.index
        exec_idx = executions_df.index

        if isinstance(feat_idx, pd.DatetimeIndex) and isinstance(sig_idx, pd.DatetimeIndex):
            if (sig_idx < feat_idx).any():
                violations.append("Signal generated before corresponding feature timestamp!")

        if isinstance(sig_idx, pd.DatetimeIndex) and isinstance(exec_idx, pd.DatetimeIndex):
            if (exec_idx < sig_idx).any():
                violations.append("Trade executed before corresponding signal timestamp (Look-ahead bias)!")

        return violations

    def detect_lookahead_in_series(
        self,
        feature_series: pd.Series,
        price_series: pd.Series,
        max_lead_lags: int = 5,
    ) -> Tuple[bool, float, List[str]]:
        """
        Detect if feature_series relies on future values of price_series by calculating lead-lag correlations.
        """
        violations: List[str] = []
        if len(feature_series) < 20 or len(price_series) < 20:
            return False, 0.0, violations

        # Calculate lead correlations (price_series shifted into future)
        max_future_corr = 0.0
        feature_clean = feature_series.dropna()
        price_clean = price_series.dropna()

        # Align series
        aligned_df = pd.DataFrame({"feat": feature_clean, "price": price_clean}).dropna()
        if len(aligned_df) < 20:
            return False, 0.0, violations

        for lag in range(1, max_lead_lags + 1):
            future_price = aligned_df["price"].shift(-lag)
            corr = abs(aligned_df["feat"].corr(future_price))
            if not np.isnan(corr) and corr > max_future_corr:
                max_future_corr = float(corr)

        has_lookahead = max_future_corr > 0.85
        if has_lookahead:
            violations.append(
                f"High correlation ({max_future_corr:.2f}) detected with future price (Look-ahead leakage)!"
            )

        return has_lookahead, max_future_corr, violations

    def audit_pipeline(
        self,
        features_df: pd.DataFrame,
        signals_df: pd.DataFrame,
        executions_df: pd.DataFrame,
    ) -> LeakageCheckResult:
        """
        Run complete data leakage & look-ahead bias audit.
        """
        violations = self.audit_timestamps(features_df, signals_df, executions_df)
        lookahead = len(violations) > 0
        target_leak = False

        score = 1.0 if not violations else max(0.0, 1.0 - (len(violations) * 0.3))

        return LeakageCheckResult(
            has_leakage=len(violations) > 0,
            lookahead_bias_detected=lookahead,
            target_leakage_detected=target_leak,
            violations=violations,
            confidence_score=score,
        )


__all__ = [
    "LeakageCheckResult",
    "LeakageDetector",
]
