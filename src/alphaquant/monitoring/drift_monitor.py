"""
AlphaQuant AI - Drift Monitor Module

Detects Concept Drift and Feature Data Drift using Kolmogorov-Smirnov (KS-test) and Population Stability Index (PSI).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import numpy as np
from scipy import stats
from typing import Dict, List, Optional, Tuple


@dataclass
class DriftAnalysisReport:
    """Feature or concept drift analysis report."""

    feature_name: str
    drift_detected: bool
    ks_statistic: float
    p_value: float
    psi_score: float
    severity: str  # HIGH, MEDIUM, LOW, NONE


class DriftMonitor:
    """
    Data & Concept Drift Monitor.
    """

    def __init__(self, p_value_threshold: float = 0.05, psi_threshold: float = 0.20) -> None:
        self.p_value_threshold = p_value_threshold
        self.psi_threshold = psi_threshold

    def calculate_psi(self, reference: np.ndarray, current: np.ndarray, num_bins: int = 10) -> float:
        """Calculate Population Stability Index (PSI) between reference and current distributions."""
        if len(reference) == 0 or len(current) == 0:
            return 0.0

        percentiles = np.linspace(0, 100, num_bins + 1)
        bins = np.percentile(reference, percentiles)
        bins[0] -= 1e-5
        bins[-1] += 1e-5

        ref_counts, _ = np.histogram(reference, bins=bins)
        curr_counts, _ = np.histogram(current, bins=bins)

        ref_pct = np.maximum(ref_counts / len(reference), 1e-4)
        curr_pct = np.maximum(curr_counts / len(current), 1e-4)

        psi = np.sum((curr_pct - ref_pct) * np.log(curr_pct / ref_pct))
        return float(psi)

    def audit_feature_drift(
        self,
        feature_name: str,
        reference_data: List[float],
        current_data: List[float],
    ) -> DriftAnalysisReport:
        """
        Audit feature distribution drift using Kolmogorov-Smirnov test and PSI.
        """
        if not reference_data or not current_data or len(reference_data) < 10 or len(current_data) < 10:
            return DriftAnalysisReport(feature_name, False, 0.0, 1.0, 0.0, "NONE")

        ref_arr = np.array(reference_data)
        curr_arr = np.array(current_data)

        # 1. Kolmogorov-Smirnov 2-sample test
        ks_res = stats.ks_2samp(ref_arr, curr_arr)
        ks_stat = float(ks_res.statistic)
        p_val = float(ks_res.pvalue)

        # 2. Population Stability Index (PSI)
        psi = self.calculate_psi(ref_arr, curr_arr)

        drift_detected = (p_val < self.p_value_threshold) or (psi >= self.psi_threshold)

        if psi >= 0.25:
            severity = "HIGH"
        elif psi >= 0.10 or p_val < 0.01:
            severity = "MEDIUM"
        elif drift_detected:
            severity = "LOW"
        else:
            severity = "NONE"

        return DriftAnalysisReport(
            feature_name=feature_name,
            drift_detected=drift_detected,
            ks_statistic=round(ks_stat, 4),
            p_value=round(p_val, 4),
            psi_score=round(psi, 4),
            severity=severity,
        )


__all__ = ["DriftAnalysisReport", "DriftMonitor"]
