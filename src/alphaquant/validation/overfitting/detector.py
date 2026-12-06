"""
AlphaQuant AI - Overfitting and Data Leakage Detector

Calculates Deflated Sharpe Ratio (DSR), Probability of Backtest Overfitting (PBO via CSCV),
and scans feature matrices for lookahead bias and target data leakage.
"""

from __future__ import annotations

from typing import List, Optional, Tuple
import math
import numpy as np
import pandas as pd
from scipy import stats

from alphaquant.validation.models import OverfittingMetrics, ValidationConfig


class OverfittingDetector:
    """
    Detects quantitative overfitting, multiple testing bias (DSR), and feature data leakage.
    """

    def __init__(self, config: Optional[ValidationConfig] = None) -> None:
        self.config = config or ValidationConfig()

    def compute_deflated_sharpe_ratio(
        self,
        returns: pd.Series,
        num_trials: int = 1,
        benchmark_sharpe: float = 0.0,
    ) -> float:
        """
        Computes Marcos Lopez de Prado's Deflated Sharpe Ratio (DSR).
        Adjusts estimated Sharpe ratio for variance of Sharpe estimates across multiple trials,
        sample size, skewness, and kurtosis.
        """
        if returns.empty or len(returns) < 5:
            return 0.0

        n = len(returns)
        std_ret = float(returns.std())
        if std_ret == 0:
            return 0.0

        mean_ret = float(returns.mean())
        sr_est = mean_ret / std_ret * math.sqrt(252)

        skew = float(stats.skew(returns))
        kurt = float(stats.kurtosis(returns, fisher=True))

        # Variance of Sharpe ratio estimator
        sr_var = (1 - skew * sr_est + (kurt + 2) / 4 * (sr_est**2)) / (n - 1)
        sr_std = math.sqrt(max(sr_var, 1e-8))

        # Expected maximum Sharpe ratio under null hypothesis of zero true skill across N trials
        if num_trials > 1:
            euler_mascheroni = 0.5772156649
            expected_max_sr = (1 - euler_mascheroni) * stats.norm.ppf(
                1 - 1 / num_trials
            ) + euler_mascheroni * stats.norm.ppf(1 - 1 / (num_trials * math.e))
        else:
            expected_max_sr = benchmark_sharpe

        z_stat = (sr_est - expected_max_sr) / sr_std
        dsr_p_value = float(stats.norm.cdf(z_stat))
        return dsr_p_value

    def compute_pbo(self, trial_returns_matrix: pd.DataFrame, num_chunks: int = 8) -> float:
        """
        Computes Probability of Backtest Overfitting (PBO) via Combinatorially Symmetric Cross-Validation.
        :param trial_returns_matrix: DataFrame where each column is a trial return series.
        :param num_chunks: Number of equal time-based chunks for CSCV splitting.
        """
        if trial_returns_matrix.empty or trial_returns_matrix.shape[1] < 2:
            return 0.0

        n_samples, n_trials = trial_returns_matrix.shape
        chunk_size = n_samples // num_chunks
        if chunk_size < 5:
            return 0.0

        overfit_count = 0
        total_combinations = 0

        # Create binary splits (e.g. 50% IS, 50% OOS across chunks)
        # For simplicity and performance, sample 100 symmetric combinations
        np.random.seed(42)
        half_chunks = num_chunks // 2

        for _ in range(min(100, 2**num_chunks)):
            is_indices = np.random.choice(num_chunks, size=half_chunks, replace=False)
            oos_indices = np.array([i for i in range(num_chunks) if i not in is_indices])

            is_mask = np.zeros(n_samples, dtype=bool)
            oos_mask = np.zeros(n_samples, dtype=bool)

            for idx in is_indices:
                is_mask[idx * chunk_size : (idx + 1) * chunk_size] = True
            for idx in oos_indices:
                oos_mask[idx * chunk_size : (idx + 1) * chunk_size] = True

            is_matrix = trial_returns_matrix.iloc[is_mask]
            oos_matrix = trial_returns_matrix.iloc[oos_mask]

            is_sharpes = is_matrix.mean() / (is_matrix.std().replace(0, np.nan))
            best_is_trial = is_sharpes.idxmax()

            oos_sharpes = oos_matrix.mean() / (oos_matrix.std().replace(0, np.nan))
            median_oos_sharpe = oos_sharpes.median()
            chosen_oos_sharpe = oos_sharpes[best_is_trial]

            if chosen_oos_sharpe < median_oos_sharpe:
                overfit_count += 1
            total_combinations += 1

        pbo = overfit_count / max(total_combinations, 1)
        return float(pbo)

    def detect_data_leakage(
        self,
        features: pd.DataFrame,
        target: pd.Series,
        max_correlation_threshold: float = 0.98,
    ) -> Tuple[bool, List[str]]:
        """
        Scans feature matrix for future lookahead leakage and target correlation anomalies.
        """
        leakage_logs: List[str] = []
        has_leakage = False

        # 1. Check direct high contemporaneous correlation with future target
        for col in features.columns:
            corr = abs(float(features[col].corr(target)))
            if corr >= max_correlation_threshold:
                has_leakage = True
                leakage_logs.append(
                    f"Suspected target leakage in feature '{col}': Correlation={corr:.4f} >= {max_correlation_threshold}"
                )

        # 2. Check for future shift leakage (feature correlated with shifted target)
        target_future = target.shift(-1)
        for col in features.columns:
            corr_future = abs(float(features[col].corr(target_future)))
            if corr_future >= max_correlation_threshold:
                has_leakage = True
                leakage_logs.append(
                    f"Lookahead bias detected in feature '{col}': Correlation with target.shift(-1)={corr_future:.4f}"
                )

        return has_leakage, leakage_logs

    def evaluate(
        self,
        returns: pd.Series,
        trial_matrix: Optional[pd.DataFrame] = None,
        features: Optional[pd.DataFrame] = None,
        target: Optional[pd.Series] = None,
        num_trials: int = 1,
    ) -> OverfittingMetrics:
        """
        Full Overfitting Laboratory evaluation.
        """
        dsr = self.compute_deflated_sharpe_ratio(returns, num_trials=num_trials)
        pbo = (
            self.compute_pbo(trial_matrix)
            if trial_matrix is not None
            else 0.0
        )

        has_leakage = False
        leakage_details: List[str] = []
        if features is not None and target is not None:
            has_leakage, leakage_details = self.detect_data_leakage(features, target)

        passed = (
            dsr >= self.config.min_deflated_sharpe_ratio
            and pbo <= self.config.max_pbo
            and not has_leakage
        )

        return OverfittingMetrics(
            deflated_sharpe_ratio=round(dsr, 4),
            pbo_probability=round(pbo, 4),
            data_leakage_detected=has_leakage,
            leakage_details=leakage_details,
            passed=passed,
        )
