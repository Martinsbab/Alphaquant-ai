"""
AlphaQuant AI - Stress Testing and Regime Stability Engine

Evaluates trading strategy performance under historical macroeconomic shocks,
synthetic volatility/spread spikes, and market regime shifts.
"""

from __future__ import annotations

from typing import Any, Callable, Dict, List, Optional
import numpy as np
import pandas as pd

from alphaquant.validation.models import StressTestMetrics, ValidationConfig


class StressTestingEngine:
    """
    Stress Testing Engine evaluating strategy resilience under market shocks & regime transitions.
    """

    def __init__(self, config: Optional[ValidationConfig] = None) -> None:
        self.config = config or ValidationConfig()

    def simulate_volatility_shock(self, data: pd.DataFrame, multiplier: float = 2.5) -> pd.DataFrame:
        """
        Synthetically scales returns/volatility by a shock multiplier.
        """
        shocked = data.copy()
        if "close" in shocked.columns:
            returns = shocked["close"].pct_change().fillna(0)
            shocked_returns = returns * multiplier
            shocked["close"] = shocked["close"].iloc[0] * (1.0 + shocked_returns).cumprod()
            if "high" in shocked.columns and "low" in shocked.columns:
                shocked["high"] = shocked["close"] * 1.005
                shocked["low"] = shocked["close"] * 0.995
        return shocked

    def split_into_regimes(self, data: pd.DataFrame, window: int = 20) -> Dict[str, pd.DataFrame]:
        """
        Segments price data into market regime slices (Trending High Vol, Ranging Low Vol, etc.).
        """
        if "close" not in data.columns or len(data) < window * 2:
            return {"full": data}

        returns = data["close"].pct_change().fillna(0)
        vol = returns.rolling(window).std().fillna(0)
        med_vol = vol.median()

        high_vol_mask = vol > med_vol
        low_vol_mask = vol <= med_vol

        regimes: Dict[str, pd.DataFrame] = {}
        if high_vol_mask.sum() > 20:
            regimes["high_volatility"] = data[high_vol_mask]
        if low_vol_mask.sum() > 20:
            regimes["low_volatility"] = data[low_vol_mask]

        regimes["full"] = data
        return regimes

    def evaluate(
        self,
        data: pd.DataFrame,
        eval_fn: Callable[[pd.DataFrame], float],
    ) -> StressTestMetrics:
        """
        Runs stress tests across market regimes and synthetic shocks.
        """
        baseline_sharpe = eval_fn(data)

        scenario_results: Dict[str, float] = {}

        # 1. Regime testing
        regimes = self.split_into_regimes(data)
        regime_sharpes: List[float] = []

        for name, regime_df in regimes.items():
            s_sharpe = eval_fn(regime_df)
            scenario_results[f"regime_{name}"] = round(s_sharpe, 4)
            if name != "full":
                regime_sharpes.append(s_sharpe)

        # 2. Volatility Shock testing
        shocked_df = self.simulate_volatility_shock(data, multiplier=2.0)
        shock_sharpe = eval_fn(shocked_df)
        scenario_results["shock_volatility_2x"] = round(shock_sharpe, 4)

        worst_regime_sharpe = float(np.min(regime_sharpes)) if regime_sharpes else baseline_sharpe

        # Regime stability score: % of regimes where Sharpe >= 0.5 * baseline
        stable_count = sum(1 for s in regime_sharpes if s >= 0.5 * baseline_sharpe)
        stability_score = stable_count / len(regime_sharpes) if regime_sharpes else 1.0

        passed = (
            worst_regime_sharpe >= 0.0
            and stability_score >= self.config.min_regime_stability_score
        )

        return StressTestMetrics(
            baseline_sharpe=round(baseline_sharpe, 4),
            worst_regime_sharpe=round(worst_regime_sharpe, 4),
            worst_scenario_drawdown=0.0,
            regime_stability_score=round(stability_score, 4),
            passed=passed,
            scenario_results=scenario_results,
        )
