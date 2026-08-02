"""
AlphaQuant AI - Walk Forward Analysis & Cross-Validation Module

Provides robust quantitative validation mechanics: Rolling Window, Expanding Window,
Anchored Walk Forward, Purged K-Fold Cross-Validation, and Embargo filtering
to eliminate look-ahead bias and autocorrelation leakage.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum, auto
from typing import Any, Callable, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

from alphaquant.shared.kernel.utils import round_price


class FoldType(Enum):
    """Validation fold generation strategy."""

    ROLLING = auto()
    EXPANDING = auto()
    ANCHORED = auto()
    PURGED_K_FOLD = auto()


@dataclass(frozen=True, slots=True)
class WalkForwardFold:
    """
    Encapsulates chronological sample indices for a single cross-validation fold.

    Attributes:
        fold_index: Zero-based fold sequence index.
        fold_type: FoldType enumeration.
        train_indices: Array of integer position indices for training.
        test_indices: Array of integer position indices for testing (out-of-sample).
        train_start: Start timestamp string of training window.
        train_end: End timestamp string of training window.
        test_start: Start timestamp string of test window.
        test_end: End timestamp string of test window.
        purged_indices: Optional list of purged indices between train and test.
        embargo_indices: Optional list of embargoed post-test indices.
    """

    fold_index: int
    fold_type: FoldType
    train_indices: np.ndarray
    test_indices: np.ndarray
    train_start: str
    train_end: str
    test_start: str
    test_end: str
    purged_indices: np.ndarray = field(default_factory=lambda: np.array([], dtype=int))
    embargo_indices: np.ndarray = field(default_factory=lambda: np.array([], dtype=int))


@dataclass(frozen=True, slots=True)
class WalkForwardMetric:
    """
    Visualization-ready Out-Of-Sample (OOS) performance metric results container.

    Attributes:
        oos_sharpe: Annualized OOS Sharpe Ratio.
        oos_cagr: OOS Compound Annual Growth Rate.
        oos_max_drawdown: OOS Maximum Drawdown percentage.
        oos_win_rate: Percentage of positive OOS periods.
        oos_calmar: OOS Calmar Ratio (CAGR / Max Drawdown).
        oos_volatility: Annualized OOS volatility.
        fold_metrics: List of metric dicts for each individual fold.
        cumulative_returns: pandas Series of stitched OOS cumulative returns (visualization ready).
        oos_returns: pandas Series of OOS daily/bar returns.
        fold_boundaries: List of fold boundary metadata for timeline plotting.
    """

    oos_sharpe: float
    oos_cagr: float
    oos_max_drawdown: float
    oos_win_rate: float
    oos_calmar: float
    oos_volatility: float
    fold_metrics: List[Dict[str, float]]
    cumulative_returns: pd.Series
    oos_returns: pd.Series
    fold_boundaries: List[Dict[str, Any]]


class WalkForwardValidator:
    """
    Quantitative Walk-Forward and Purged K-Fold Validator engine.

    Enforces strict temporal ordering, Purging, and Embargo rules to guarantee no look-ahead bias.
    """

    def generate_rolling_folds(
        self,
        df: pd.DataFrame,
        train_size: int,
        test_size: int,
        step: int = -1,
    ) -> List[WalkForwardFold]:
        """
        Generate fixed-length rolling window train/test folds.

        Args:
            df: Market data DataFrame.
            train_size: Number of bars in training window.
            test_size: Number of bars in out-of-sample test window.
            step: Step size for advancing window (defaults to test_size if <= 0).

        Returns:
            List of WalkForwardFold instances.
        """
        n = len(df)
        if train_size <= 0 or test_size <= 0 or train_size + test_size > n:
            raise ValueError("Invalid train_size or test_size dimensions for dataset length.")

        step_size = step if step > 0 else test_size
        folds: List[WalkForwardFold] = []
        fold_idx = 0

        start = 0
        while start + train_size + test_size <= n:
            train_idx = np.arange(start, start + train_size)
            test_idx = np.arange(start + train_size, start + train_size + test_size)

            train_start_str = str(df.index[train_idx[0]])
            train_end_str = str(df.index[train_idx[-1]])
            test_start_str = str(df.index[test_idx[0]])
            test_end_str = str(df.index[test_idx[-1]])

            fold = WalkForwardFold(
                fold_index=fold_idx,
                fold_type=FoldType.ROLLING,
                train_indices=train_idx,
                test_indices=test_idx,
                train_start=train_start_str,
                train_end=train_end_str,
                test_start=test_start_str,
                test_end=test_end_str,
            )
            folds.append(fold)
            fold_idx += 1
            start += step_size

        return folds

    def generate_expanding_folds(
        self,
        df: pd.DataFrame,
        min_train_size: int,
        test_size: int,
        step: int = -1,
    ) -> List[WalkForwardFold]:
        """
        Generate expanding window train/test folds (train window grows from min_train_size).

        Args:
            df: Market data DataFrame.
            min_train_size: Initial minimum training window size.
            test_size: Number of bars in test window.
            step: Step size for expanding train set (defaults to test_size if <= 0).

        Returns:
            List of WalkForwardFold instances.
        """
        n = len(df)
        if min_train_size <= 0 or test_size <= 0 or min_train_size + test_size > n:
            raise ValueError("Invalid min_train_size or test_size parameters.")

        step_size = step if step > 0 else test_size
        folds: List[WalkForwardFold] = []
        fold_idx = 0

        train_end = min_train_size
        while train_end + test_size <= n:
            train_idx = np.arange(0, train_end)
            test_idx = np.arange(train_end, train_end + test_size)

            train_start_str = str(df.index[train_idx[0]])
            train_end_str = str(df.index[train_idx[-1]])
            test_start_str = str(df.index[test_idx[0]])
            test_end_str = str(df.index[test_idx[-1]])

            fold = WalkForwardFold(
                fold_index=fold_idx,
                fold_type=FoldType.EXPANDING,
                train_indices=train_idx,
                test_indices=test_idx,
                train_start=train_start_str,
                train_end=train_end_str,
                test_start=test_start_str,
                test_end=test_end_str,
            )
            folds.append(fold)
            fold_idx += 1
            train_end += step_size

        return folds

    def generate_anchored_folds(
        self,
        df: pd.DataFrame,
        anchor_idx: int,
        test_size: int,
        step: int = -1,
    ) -> List[WalkForwardFold]:
        """
        Generate anchored walk-forward folds starting from fixed anchor_idx.

        Args:
            df: Market data DataFrame.
            anchor_idx: Fixed starting index anchor.
            test_size: Test window size.
            step: Step size.

        Returns:
            List of WalkForwardFold instances.
        """
        return self.generate_expanding_folds(
            df=df.iloc[anchor_idx:],
            min_train_size=test_size,
            test_size=test_size,
            step=step,
        )

    def generate_purged_kfold_folds(
        self,
        df: pd.DataFrame,
        n_splits: int = 5,
        pct_embargo: float = 0.01,
        purge_length: int = 0,
    ) -> List[WalkForwardFold]:
        """
        Generate Purged K-Fold Cross-Validation folds with Purging and Embargo filtering.

        Eliminates overlapping outcome look-ahead leakage (purging) and post-test autocorrelation (embargo).

        Args:
            df: Market data DataFrame.
            n_splits: Number of K folds.
            pct_embargo: Embargo percentage of total dataset length applied after test fold.
            purge_length: Number of bars to purge before test fold start.

        Returns:
            List of WalkForwardFold instances.
        """
        n = len(df)
        if n_splits < 2 or n_splits > n:
            raise ValueError(f"Invalid n_splits {n_splits} for dataset length {n}.")

        embargo_length = int(n * pct_embargo)
        fold_size = n // n_splits
        folds: List[WalkForwardFold] = []

        all_indices = np.arange(n)

        for k in range(n_splits):
            test_start = k * fold_size
            test_end = (k + 1) * fold_size if k < n_splits - 1 else n
            test_idx = np.arange(test_start, test_end)

            # Purge indices immediately preceding test_start
            purge_start = max(0, test_start - purge_length)
            purged_idx = np.arange(purge_start, test_start)

            # Embargo indices immediately following test_end
            embargo_end = min(n, test_end + embargo_length)
            embargo_idx = np.arange(test_end, embargo_end)

            # Exclude test, purged, and embargoed indices from training set
            excluded_set = set(test_idx).union(set(purged_idx)).union(set(embargo_idx))
            train_idx = np.array([i for i in all_indices if i not in excluded_set], dtype=int)

            if len(train_idx) == 0:
                continue

            train_start_str = str(df.index[train_idx[0]])
            train_end_str = str(df.index[train_idx[-1]])
            test_start_str = str(df.index[test_idx[0]])
            test_end_str = str(df.index[test_idx[-1]])

            fold = WalkForwardFold(
                fold_index=k,
                fold_type=FoldType.PURGED_K_FOLD,
                train_indices=train_idx,
                test_indices=test_idx,
                train_start=train_start_str,
                train_end=train_end_str,
                test_start=test_start_str,
                test_end=test_end_str,
                purged_indices=purged_idx,
                embargo_indices=embargo_idx,
            )
            folds.append(fold)

        return folds

    def evaluate(
        self,
        df: pd.DataFrame,
        folds: List[WalkForwardFold],
        strategy_eval_fn: Callable[[pd.DataFrame, pd.DataFrame], pd.Series],
    ) -> WalkForwardMetric:
        """
        Execute strategy evaluation across all walk-forward folds out-of-sample (OOS).

        Stitches non-overlapping OOS return series, computes performance metrics,
        and generates visualization-ready outputs.

        Args:
            df: Full market data DataFrame.
            folds: List of generated WalkForwardFold objects.
            strategy_eval_fn: Strategy evaluation callable `fn(train_df, test_df) -> oos_returns_series`.

        Returns:
            WalkForwardMetric object ready for plotting and reporting.
        """
        if not folds:
            raise ValueError("Cannot evaluate empty list of folds.")

        fold_metrics: List[Dict[str, float]] = []
        oos_return_series_list: List[pd.Series] = []
        fold_boundaries: List[Dict[str, Any]] = []

        for fold in folds:
            train_df = df.iloc[fold.train_indices]
            test_df = df.iloc[fold.test_indices]

            # Execute strategy evaluation out-of-sample
            oos_returns = strategy_eval_fn(train_df, test_df)

            if oos_returns.empty:
                continue

            # Compute single-fold metrics
            f_sharpe = self._calc_sharpe(oos_returns)
            f_cagr = self._calc_cagr(oos_returns)
            f_mdd = self._calc_max_drawdown(oos_returns)
            f_win_rate = float((oos_returns > 0).mean()) if len(oos_returns) > 0 else 0.0

            fold_metrics.append(
                {
                    "fold_index": fold.fold_index,
                    "sharpe": round(f_sharpe, 4),
                    "cagr": round(f_cagr, 4),
                    "max_drawdown": round(f_mdd, 4),
                    "win_rate": round(f_win_rate, 4),
                }
            )

            oos_return_series_list.append(oos_returns)

            fold_boundaries.append(
                {
                    "fold_index": fold.fold_index,
                    "train_start": fold.train_start,
                    "train_end": fold.train_end,
                    "test_start": fold.test_start,
                    "test_end": fold.test_end,
                }
            )

        if not oos_return_series_list:
            raise ValueError("Strategy evaluation produced no out-of-sample returns.")

        # Concatenate out-of-sample return series chronologically
        combined_oos_returns = pd.concat(oos_return_series_list).sort_index()
        combined_oos_returns = combined_oos_returns[~combined_oos_returns.index.duplicated(keep="first")]

        cumulative_returns = (1 + combined_oos_returns).cumprod() - 1

        overall_sharpe = self._calc_sharpe(combined_oos_returns)
        overall_cagr = self._calc_cagr(combined_oos_returns)
        overall_mdd = self._calc_max_drawdown(combined_oos_returns)
        overall_win_rate = float((combined_oos_returns > 0).mean()) if len(combined_oos_returns) > 0 else 0.0
        overall_vol = float(combined_oos_returns.std() * np.sqrt(252)) if len(combined_oos_returns) > 0 else 0.0
        overall_calmar = (overall_cagr / abs(overall_mdd)) if overall_mdd != 0 else 0.0

        return WalkForwardMetric(
            oos_sharpe=round(overall_sharpe, 4),
            oos_cagr=round(overall_cagr, 4),
            oos_max_drawdown=round(overall_mdd, 4),
            oos_win_rate=round(overall_win_rate, 4),
            oos_calmar=round(overall_calmar, 4),
            oos_volatility=round(overall_vol, 4),
            fold_metrics=fold_metrics,
            cumulative_returns=cumulative_returns,
            oos_returns=combined_oos_returns,
            fold_boundaries=fold_boundaries,
        )

    @staticmethod
    def _calc_sharpe(returns: pd.Series, risk_free_rate: float = 0.0, periods: int = 252) -> float:
        if returns.empty or returns.std() == 0:
            return 0.0
        excess = returns - (risk_free_rate / periods)
        return float((excess.mean() / excess.std()) * np.sqrt(periods))

    @staticmethod
    def _calc_cagr(returns: pd.Series, periods: int = 252) -> float:
        if returns.empty:
            return 0.0
        total_ret = float((1 + returns).prod() - 1)
        num_years = len(returns) / periods
        if num_years <= 0 or (1 + total_ret) <= 0:
            return 0.0
        return float((1 + total_ret) ** (1 / num_years) - 1)

    @staticmethod
    def _calc_max_drawdown(returns: pd.Series) -> float:
        if returns.empty:
            return 0.0
        cum_ret = (1 + returns).cumprod()
        peak = cum_ret.cummax()
        dd = (cum_ret - peak) / peak
        return float(dd.min())


__all__ = [
    "FoldType",
    "WalkForwardFold",
    "WalkForwardMetric",
    "WalkForwardValidator",
]
