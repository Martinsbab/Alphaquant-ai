"""
AlphaQuant AI - Forward Testing & Strategy Drift Evaluator

Tracks paper trading execution against expected backtest performance to detect
microstructure slippage, execution drift, and statistical degradation.
"""

from __future__ import annotations

from typing import Optional
import numpy as np
import pandas as pd

from alphaquant.validation.models import ForwardTestMetrics, ValidationConfig


class ForwardTestingEvaluator:
    """
    Evaluates real-time paper trading returns against backtest benchmark returns.
    """

    def __init__(self, config: Optional[ValidationConfig] = None) -> None:
        self.config = config or ValidationConfig()

    def evaluate(
        self,
        backtest_returns: pd.Series,
        paper_returns: pd.Series,
        max_degradation_threshold: float = 0.40,
    ) -> ForwardTestMetrics:
        """
        Calculates tracking error and performance degradation between backtest and paper returns.
        """
        if backtest_returns.empty or paper_returns.empty:
            return ForwardTestMetrics(
                backtest_sharpe=0.0,
                paper_sharpe=0.0,
                tracking_error=0.0,
                sharpe_degradation=1.0,
                drift_detected=True,
                passed=False,
            )

        def get_sharpe(s: pd.Series) -> float:
            std = float(s.std())
            return float(s.mean() / std * np.sqrt(252)) if std > 0 else 0.0

        bt_sharpe = get_sharpe(backtest_returns)
        paper_sharpe = get_sharpe(paper_returns)

        # Align series to compute tracking error
        df = pd.DataFrame({"bt": backtest_returns, "paper": paper_returns}).dropna()
        if not df.empty:
            diff = df["paper"] - df["bt"]
            tracking_error = float(diff.std() * np.sqrt(252))
        else:
            tracking_error = 0.0

        degradation = (
            (bt_sharpe - paper_sharpe) / max(abs(bt_sharpe), 1e-6)
            if bt_sharpe > 0
            else 0.0
        )

        drift_detected = degradation > max_degradation_threshold
        passed = not drift_detected and paper_sharpe >= self.config.min_oos_sharpe

        return ForwardTestMetrics(
            backtest_sharpe=round(bt_sharpe, 4),
            paper_sharpe=round(paper_sharpe, 4),
            tracking_error=round(tracking_error, 4),
            sharpe_degradation=round(degradation, 4),
            drift_detected=drift_detected,
            passed=passed,
        )
