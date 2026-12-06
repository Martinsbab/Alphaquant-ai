"""
AlphaQuant AI - Walk-Forward Optimization (WFO) & Validation Engine

Performs rolling Walk-Forward Optimization and Walk-Forward Analysis (WFA):
1. In-Sample (IS) training window rolling over out-of-sample (OOS) testing windows.
2. Calculates Walk-Forward Efficiency (WFE): WFE = (OOS Annualized Return / IS Annualized Return) * 100%.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple
import logging
import pandas as pd

logger = logging.getLogger(__name__)


@dataclass
class WalkForwardSliceResult:
    """Result of a single Walk-Forward window slice."""

    slice_id: int
    train_start: datetime
    train_end: datetime
    test_start: datetime
    test_end: datetime
    is_return: float
    oos_return: float
    is_sharpe: float
    oos_sharpe: float
    wfe_pct: float  # Walk-Forward Efficiency %


@dataclass
class WalkForwardValidationResult:
    """Summary result of complete Walk-Forward validation."""

    total_slices: int
    mean_wfe_pct: float
    overall_is_return: float
    overall_oos_return: float
    overall_oos_sharpe: float
    is_robust: bool  # True if WFE >= 50%
    slice_results: List[WalkForwardSliceResult]


class WalkForwardValidator:
    """
    Walk-Forward Optimization & Analysis Engine.
    """

    def __init__(
        self,
        train_window_bars: int = 252,
        test_window_bars: int = 63,
        min_wfe_threshold_pct: float = 50.0,
    ) -> None:
        self.train_window_bars = train_window_bars
        self.test_window_bars = test_window_bars
        self.min_wfe_threshold_pct = min_wfe_threshold_pct

    def generate_slices(self, data_df: pd.DataFrame) -> List[Tuple[pd.DataFrame, pd.DataFrame]]:
        """
        Slice DataFrame into rolling (Train, Test) window tuples.
        """
        slices: List[Tuple[pd.DataFrame, pd.DataFrame]] = []
        n = len(data_df)
        step = self.test_window_bars

        start = 0
        while start + self.train_window_bars + self.test_window_bars <= n:
            train_df = data_df.iloc[start : start + self.train_window_bars]
            test_df = data_df.iloc[
                start + self.train_window_bars : start + self.train_window_bars + self.test_window_bars
            ]
            slices.append((train_df, test_df))
            start += step

        return slices

    def evaluate_walk_forward(
        self,
        slice_metrics: List[Tuple[float, float, float, float]],
    ) -> WalkForwardValidationResult:
        """
        Evaluate WFE and robustness across all slice metrics (IS_Return, OOS_Return, IS_Sharpe, OOS_Sharpe).
        """
        if not slice_metrics:
            return WalkForwardValidationResult(
                total_slices=0,
                mean_wfe_pct=0.0,
                overall_is_return=0.0,
                overall_oos_return=0.0,
                overall_oos_sharpe=0.0,
                is_robust=False,
                slice_results=[],
            )

        slice_results: List[WalkForwardSliceResult] = []
        wfe_list: List[float] = []

        now = datetime.now()
        for idx, (is_ret, oos_ret, is_sh, oos_sh) in enumerate(slice_metrics):
            wfe = (oos_ret / is_ret * 100.0) if is_ret > 0 else 0.0
            wfe_list.append(wfe)

            slice_results.append(
                WalkForwardSliceResult(
                    slice_id=idx + 1,
                    train_start=now,
                    train_end=now,
                    test_start=now,
                    test_end=now,
                    is_return=round(is_ret, 4),
                    oos_return=round(oos_ret, 4),
                    is_sharpe=round(is_sh, 2),
                    oos_sharpe=round(oos_sh, 2),
                    wfe_pct=round(wfe, 2),
                )
            )

        mean_wfe = float(pd.Series(wfe_list).mean())
        tot_is = sum(m[0] for m in slice_metrics)
        tot_oos = sum(m[1] for m in slice_metrics)
        mean_oos_sh = float(pd.Series([m[3] for m in slice_metrics]).mean())

        is_robust = mean_wfe >= self.min_wfe_threshold_pct and tot_oos > 0

        return WalkForwardValidationResult(
            total_slices=len(slice_results),
            mean_wfe_pct=round(mean_wfe, 2),
            overall_is_return=round(tot_is, 4),
            overall_oos_return=round(tot_oos, 4),
            overall_oos_sharpe=round(mean_oos_sh, 2),
            is_robust=is_robust,
            slice_results=slice_results,
        )


__all__ = [
    "WalkForwardSliceResult",
    "WalkForwardValidationResult",
    "WalkForwardValidator",
]
