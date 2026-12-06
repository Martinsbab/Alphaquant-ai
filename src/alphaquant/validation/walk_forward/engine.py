"""
AlphaQuant AI - Walk Forward Validation Engine

Implements Anchored and Rolling Walk-Forward Optimization (WFO) and Out-Of-Sample (OOS)
validation to measure Walk-Forward Efficiency (WFE) and prevent in-sample overfitting.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Dict, List, Optional, Tuple
import logging
import numpy as np
import pandas as pd

from alphaquant.validation.models import ValidationConfig, WalkForwardMetrics

logger = logging.getLogger(__name__)


@dataclass
class WalkForwardWindow:
    window_id: int
    is_start: pd.Timestamp
    is_end: pd.Timestamp
    oos_start: pd.Timestamp
    oos_end: pd.Timestamp
    is_sharpe: float = 0.0
    oos_sharpe: float = 0.0
    best_params: Dict[str, Any] = field(default_factory=dict) if "field" in globals() else None

    def __post_init__(self) -> None:
        if self.best_params is None:
            self.best_params = {}


class WalkForwardEngine:
    """
    Anchored and Rolling Walk-Forward Validation Engine.
    Splits price data into In-Sample (IS) training periods and Out-Of-Sample (OOS) validation periods.
    """

    def __init__(
        self,
        config: Optional[ValidationConfig] = None,
        num_windows: int = 5,
        anchored: bool = False,
        is_ratio: float = 0.70,
    ) -> None:
        self.config = config or ValidationConfig()
        self.num_windows = num_windows
        self.anchored = anchored
        self.is_ratio = is_ratio

    def create_windows(self, data: pd.DataFrame) -> List[WalkForwardWindow]:
        """
        Generates rolling or anchored walk-forward time windows.
        """
        if data.empty or len(data) < 100:
            raise ValueError("Insufficient data points for Walk-Forward validation (min 100).")

        timestamps = data.index
        total_len = len(timestamps)
        step_size = total_len // (self.num_windows + 1)

        windows: List[WalkForwardWindow] = []

        for i in range(self.num_windows):
            if self.anchored:
                is_start_idx = 0
            else:
                is_start_idx = i * step_size

            is_end_idx = is_start_idx + int(step_size * self.is_ratio)
            oos_start_idx = is_end_idx
            oos_end_idx = min(oos_start_idx + step_size, total_len - 1)

            if oos_start_idx >= total_len - 1:
                break

            window = WalkForwardWindow(
                window_id=i + 1,
                is_start=pd.Timestamp(timestamps[is_start_idx]),
                is_end=pd.Timestamp(timestamps[is_end_idx]),
                oos_start=pd.Timestamp(timestamps[oos_start_idx]),
                oos_end=pd.Timestamp(timestamps[oos_end_idx]),
            )
            windows.append(window)

        return windows

    def evaluate(
        self,
        data: pd.DataFrame,
        optimize_fn: Callable[[pd.DataFrame], Tuple[Dict[str, Any], float]],
        evaluate_fn: Callable[[pd.DataFrame, Dict[str, Any]], float],
    ) -> WalkForwardMetrics:
        """
        Executes Walk-Forward validation by running optimize_fn on IS data and evaluate_fn on OOS data.

        :param data: Complete market price dataframe with DatetimeIndex
        :param optimize_fn: Function taking IS DataFrame and returning (best_params, is_sharpe)
        :param evaluate_fn: Function taking OOS DataFrame & best_params and returning oos_sharpe
        """
        windows = self.create_windows(data)
        is_sharpes: List[float] = []
        oos_sharpes: List[float] = []
        details: List[Dict[str, Any]] = []

        for win in windows:
            is_data = data.loc[win.is_start : win.is_end]
            oos_data = data.loc[win.oos_start : win.oos_end]

            best_params, is_sharpe = optimize_fn(is_data)
            oos_sharpe = evaluate_fn(oos_data, best_params)

            win.is_sharpe = is_sharpe
            win.oos_sharpe = oos_sharpe
            win.best_params = best_params

            is_sharpes.append(is_sharpe)
            oos_sharpes.append(oos_sharpe)

            details.append(
                {
                    "window_id": win.window_id,
                    "is_range": f"{win.is_start.date()} to {win.is_end.date()}",
                    "oos_range": f"{win.oos_start.date()} to {win.oos_end.date()}",
                    "is_sharpe": round(is_sharpe, 4),
                    "oos_sharpe": round(oos_sharpe, 4),
                    "wfe": round(oos_sharpe / max(is_sharpe, 1e-6), 4),
                    "best_params": best_params,
                }
            )

        mean_is = float(np.mean(is_sharpes)) if is_sharpes else 0.0
        mean_oos = float(np.mean(oos_sharpes)) if oos_sharpes else 0.0
        wfe = mean_oos / max(mean_is, 1e-6) if mean_is > 0 else 0.0

        passed = (
            mean_oos >= self.config.min_oos_sharpe
            and wfe >= self.config.min_walk_forward_efficiency
        )

        return WalkForwardMetrics(
            is_sharpe_mean=round(mean_is, 4),
            oos_sharpe_mean=round(mean_oos, 4),
            walk_forward_efficiency=round(wfe, 4),
            num_windows=len(windows),
            passed=passed,
            window_details=details,
        )
