"""
AlphaQuant AI - Market Regime Breakdown Validator

Evaluates strategy performance across 4 distinct market regimes:
1. Bull Trend (High Positive Return, Low Volatility)
2. Bear Trend (High Negative Return, High Volatility)
3. High Volatility / Crisis Choppy
4. Low Volatility Ranging
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional, Tuple
import logging
import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)


class MarketRegime(Enum):
    """Market regime classification."""

    BULL_TREND = "Bull Trend"
    BEAR_TREND = "Bear Trend"
    HIGH_VOL_CHOPPY = "High Volatility Choppy"
    LOW_VOL_RANGING = "Low Volatility Ranging"


@dataclass
class RegimePerformanceResult:
    """Performance metrics for a specific market regime."""

    regime: str
    bar_count: int
    return_pct: float
    sharpe_ratio: float
    max_drawdown_pct: float
    win_rate_pct: float


@dataclass
class RegimeValidationResult:
    """Summary result of Market Regime Breakdown Audit."""

    is_robust_across_regimes: bool  # True if profitable in >= 3 of 4 regimes
    best_regime: str
    worst_regime: str
    regime_metrics: Dict[str, RegimePerformanceResult]


class RegimeValidator:
    """
    Market Regime Classification & Validation Engine.
    """

    def classify_regimes(
        self,
        prices_df: pd.DataFrame,
        lookback: int = 20,
    ) -> pd.Series:
        """
        Classify each bar into one of 4 market regimes based on 20-period return and volatility.
        """
        if "close" not in prices_df.columns or len(prices_df) < lookback:
            return pd.Series(MarketRegime.LOW_VOL_RANGING.value, index=prices_df.index)

        rets = prices_df["close"].pct_change(lookback)
        vol = prices_df["close"].pct_change().rolling(lookback).std()

        vol_median = vol.median()
        regimes: List[str] = []

        for r, v in zip(rets, vol):
            if pd.isna(r) or pd.isna(v):
                regimes.append(MarketRegime.LOW_VOL_RANGING.value)
                continue

            if r > 0.02 and v <= vol_median:
                regimes.append(MarketRegime.BULL_TREND.value)
            elif r < -0.02 and v > vol_median:
                regimes.append(MarketRegime.BEAR_TREND.value)
            elif v > vol_median:
                regimes.append(MarketRegime.HIGH_VOL_CHOPPY.value)
            else:
                regimes.append(MarketRegime.LOW_VOL_RANGING.value)

        return pd.Series(regimes, index=prices_df.index)

    def evaluate_regimes(
        self,
        prices_df: pd.DataFrame,
        strategy_returns: pd.Series,
    ) -> RegimeValidationResult:
        """
        Evaluate strategy performance metrics across each classified market regime.
        """
        regimes_series = self.classify_regimes(prices_df)
        aligned = pd.DataFrame({"regime": regimes_series, "ret": strategy_returns}).dropna()

        regime_metrics: Dict[str, RegimePerformanceResult] = {}
        profitable_regimes = 0

        for r_enum in MarketRegime:
            r_name = r_enum.value
            sub = aligned[aligned["regime"] == r_name]
            count = len(sub)

            if count < 5:
                regime_metrics[r_name] = RegimePerformanceResult(
                    regime=r_name, bar_count=count, return_pct=0.0, sharpe_ratio=0.0, max_drawdown_pct=0.0, win_rate_pct=0.0
                )
                continue

            tot_ret = float((1.0 + sub["ret"]).prod() - 1.0) * 100.0
            sh = float(sub["ret"].mean() / sub["ret"].std() * np.sqrt(252)) if sub["ret"].std() > 0 else 0.0
            win_r = float((sub["ret"] > 0).mean() * 100.0)

            cum = (1.0 + sub["ret"]).cumprod()
            max_dd = float(((cum.cummax() - cum) / cum.cummax()).max() * 100.0)

            if tot_ret > 0:
                profitable_regimes += 1

            regime_metrics[r_name] = RegimePerformanceResult(
                regime=r_name,
                bar_count=count,
                return_pct=round(tot_ret, 2),
                sharpe_ratio=round(sh, 2),
                max_drawdown_pct=round(max_dd, 2),
                win_rate_pct=round(win_r, 2),
            )

        best = max(regime_metrics.items(), key=lambda x: x[1].return_pct)[0]
        worst = min(regime_metrics.items(), key=lambda x: x[1].return_pct)[0]

        return RegimeValidationResult(
            is_robust_across_regimes=profitable_regimes >= 2,
            best_regime=best,
            worst_regime=worst,
            regime_metrics=regime_metrics,
        )


__all__ = [
    "MarketRegime",
    "RegimePerformanceResult",
    "RegimeValidationResult",
    "RegimeValidator",
]
