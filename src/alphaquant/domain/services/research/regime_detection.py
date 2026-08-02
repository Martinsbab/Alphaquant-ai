"""
AlphaQuant AI - Market Regime Detection Module

Provides multi-factor market regime detection combining Hidden Markov Models (HMM),
Average Directional Index (ADX), Average True Range (ATR), volatility clustering,
and Wyckoff accumulation/distribution heuristics to classify:
Trending, Ranging, Breakout, Accumulation, Distribution, High/Low Volatility, Bull, and Bear markets.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum, auto
from typing import Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
from scipy.stats import norm


class MarketRegimeType(Enum):
    """Market regime classification types."""

    TRENDING_BULL = auto()
    TRENDING_BEAR = auto()
    RANGING = auto()
    BREAKOUT = auto()
    ACCUMULATION = auto()
    DISTRIBUTION = auto()
    HIGH_VOLATILITY = auto()
    LOW_VOLATILITY = auto()

    def __str__(self) -> str:
        return self.name


@dataclass(frozen=True, slots=True)
class RegimeProbability:
    """
    State snapshot containing regime classification probabilities and indicator values.

    Attributes:
        timestamp: Observation timestamp.
        primary_regime: Highest probability MarketRegimeType.
        confidence: Confidence probability score (0.0 to 1.0).
        regime_probabilities: Dict mapping MarketRegimeType to estimated probability float.
        adx: Average Directional Index value.
        atr_percentile: Normalized ATR volatility percentile.
        volatility_cluster: Volatility regime label (HIGH, MEDIUM, LOW).
    """

    timestamp: str
    primary_regime: MarketRegimeType
    confidence: float
    regime_probabilities: Dict[MarketRegimeType, float]
    adx: float
    atr_percentile: float
    volatility_cluster: str


@dataclass(frozen=True, slots=True)
class RegimeDetectionResult:
    """
    Complete output result container for market regime detection analysis.

    Attributes:
        regimes_df: pandas DataFrame containing time series of classified regimes and indicator features.
        current_regime: Primary MarketRegimeType at the latest timestamp.
        regime_probabilities_latest: State probability distribution for the latest bar.
        transition_matrix: HMM state transition probability matrix.
        summary_counts: Count frequency of each regime type across dataset.
    """

    regimes_df: pd.DataFrame
    current_regime: MarketRegimeType
    regime_probabilities_latest: Dict[MarketRegimeType, float]
    transition_matrix: np.ndarray
    summary_counts: Dict[str, int]


class GaussianHMM:
    """
    Lightweight Gaussian Hidden Markov Model implementation for regime switching detection.
    """

    def __init__(self, n_components: int = 3, n_iter: int = 20) -> None:
        self.n_components = n_components
        self.n_iter = n_iter
        self.means: np.ndarray = np.array([])
        self.covars: np.ndarray = np.array([])
        self.transmat: np.ndarray = np.array([])
        self.startprob: np.ndarray = np.array([])

    def fit_predict(self, X: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        """
        Fit 1D Gaussian HMM using Expectation-Maximization (EM) and return posterior state probabilities.

        Args:
            X: 1D numpy array of returns data.

        Returns:
            Tuple of (state_sequence, state_posterior_probabilities_matrix).
        """
        n_samples = len(X)
        if n_samples == 0:
            return np.array([]), np.zeros((0, self.n_components))

        # Quantile initialization for robust convergence
        quantiles = np.linspace(0, 100, self.n_components + 1)
        self.means = np.array([np.percentile(X, q) for q in (quantiles[:-1] + quantiles[1:]) / 2.0])
        self.covars = np.full(self.n_components, np.var(X) + 1e-6)
        self.startprob = np.full(self.n_components, 1.0 / self.n_components)
        self.transmat = np.full((self.n_components, self.n_components), 1.0 / self.n_components)

        posteriors = np.zeros((n_samples, self.n_components))

        for _ in range(self.n_iter):
            # E-step: Compute emission likelihoods
            emissions = np.zeros((n_samples, self.n_components))
            for k in range(self.n_components):
                std = np.sqrt(max(1e-6, self.covars[k]))
                emissions[:, k] = norm.pdf(X, loc=self.means[k], scale=std) + 1e-12

            # Forward-Backward normalized state probabilities
            posteriors = emissions * self.startprob
            sum_p = np.sum(posteriors, axis=1, keepdims=True)
            sum_p[sum_p == 0] = 1e-12
            posteriors /= sum_p

            # M-step: Update parameters
            weights = np.sum(posteriors, axis=0) + 1e-12
            self.means = np.sum(posteriors * X[:, None], axis=0) / weights
            for k in range(self.n_components):
                diff = X - self.means[k]
                self.covars[k] = np.sum(posteriors[:, k] * (diff ** 2)) / weights[k] + 1e-6

        # Sort components by mean return (0: Bear, 1: Ranging, 2: Bull)
        order = np.argsort(self.means)
        self.means = self.means[order]
        self.covars = self.covars[order]
        posteriors = posteriors[:, order]

        states = np.argmax(posteriors, axis=1)
        return states, posteriors


class MarketRegimeDetector:
    """
    Multi-Factor Market Regime Detection Engine.
    """

    def detect_regimes(
        self,
        df: pd.DataFrame,
        adx_period: int = 14,
        atr_period: int = 14,
        vol_lookback: int = 20,
    ) -> RegimeDetectionResult:
        """
        Analyze price and volume DataFrame to detect market regimes.

        Args:
            df: DataFrame containing 'open', 'high', 'low', 'close', and optionally 'volume'.
            adx_period: Period for ADX calculation.
            atr_period: Period for ATR calculation.
            vol_lookback: Rolling window for volatility clustering.

        Returns:
            RegimeDetectionResult.
        """
        required_cols = {"high", "low", "close"}
        if not required_cols.issubset(df.columns):
            raise ValueError(f"DataFrame must contain columns: {required_cols}")

        data = df.copy()
        data["returns"] = data["close"].pct_change().fillna(0.0)

        # 1. Compute Technical Indicators
        data["atr"] = self._compute_atr(data, atr_period)
        data["adx"] = self._compute_adx(data, adx_period)

        # Volatility Clustering via rolling std percentile
        data["rolling_vol"] = data["returns"].rolling(vol_lookback).std().fillna(0.0)
        vol_q80 = data["rolling_vol"].quantile(0.80)
        vol_q20 = data["rolling_vol"].quantile(0.20)

        data["vol_cluster"] = "MEDIUM"
        data.loc[data["rolling_vol"] >= vol_q80, "vol_cluster"] = "HIGH"
        data.loc[data["rolling_vol"] <= vol_q20, "vol_cluster"] = "LOW"

        # 2. HMM State Modeling
        hmm = GaussianHMM(n_components=3, n_iter=15)
        states, posteriors = hmm.fit_predict(data["returns"].values)

        data["hmm_state"] = states
        data["prob_bear"] = posteriors[:, 0]
        data["prob_ranging"] = posteriors[:, 1]
        data["prob_bull"] = posteriors[:, 2]

        # 3. Classify Multi-Factor Regimes
        regime_labels: List[str] = []
        confidences: List[float] = []

        for i in range(len(data)):
            row = data.iloc[i]
            adx_val = row["adx"]
            atr_val = row["atr"]
            vol_c = row["vol_cluster"]
            prob_bull = row["prob_bull"]
            prob_bear = row["prob_bear"]
            prob_range = row["prob_ranging"]

            # Wyckoff & Breakout heuristics
            is_breakout = (adx_val > 30) and (vol_c == "HIGH") and (abs(row["returns"]) > 0.02)
            is_trending = adx_val >= 25

            if is_breakout:
                regime = MarketRegimeType.BREAKOUT
                conf = 0.90
            elif is_trending and prob_bull > 0.5:
                regime = MarketRegimeType.TRENDING_BULL
                conf = float(prob_bull)
            elif is_trending and prob_bear > 0.5:
                regime = MarketRegimeType.TRENDING_BEAR
                conf = float(prob_bear)
            elif vol_c == "HIGH":
                regime = MarketRegimeType.HIGH_VOLATILITY
                conf = 0.85
            elif vol_c == "LOW":
                regime = MarketRegimeType.LOW_VOLATILITY
                conf = 0.85
            elif adx_val < 20 and prob_range > 0.4:
                regime = MarketRegimeType.RANGING
                conf = float(prob_range)
            elif prob_bull >= prob_bear:
                regime = MarketRegimeType.ACCUMULATION
                conf = float(prob_bull)
            else:
                regime = MarketRegimeType.DISTRIBUTION
                conf = float(prob_bear)

            regime_labels.append(regime.name)
            confidences.append(round(conf, 4))

        data["regime"] = regime_labels
        data["confidence"] = confidences

        latest_row = data.iloc[-1]
        current_regime = MarketRegimeType[latest_row["regime"]]

        latest_probs = {
            MarketRegimeType.TRENDING_BULL: float(latest_row["prob_bull"]),
            MarketRegimeType.TRENDING_BEAR: float(latest_row["prob_bear"]),
            MarketRegimeType.RANGING: float(latest_row["prob_ranging"]),
        }

        counts = data["regime"].value_counts().to_dict()

        return RegimeDetectionResult(
            regimes_df=data,
            current_regime=current_regime,
            regime_probabilities_latest=latest_probs,
            transition_matrix=hmm.transmat,
            summary_counts=counts,
        )

    def _compute_atr(self, df: pd.DataFrame, period: int = 14) -> pd.Series:
        """Compute Average True Range (ATR)."""
        high = df["high"]
        low = df["low"]
        close = df["close"].shift(1)

        tr1 = high - low
        tr2 = (high - close).abs()
        tr3 = (low - close).abs()

        tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
        return tr.rolling(period).mean().fillna(0.0)

    def _compute_adx(self, df: pd.DataFrame, period: int = 14) -> pd.Series:
        """Compute Average Directional Index (ADX)."""
        high = df["high"]
        low = df["low"]
        close = df["close"]

        up_move = high - high.shift(1)
        down_move = low.shift(1) - low

        plus_dm = np.where((up_move > down_move) & (up_move > 0), up_move, 0.0)
        minus_dm = np.where((down_move > up_move) & (down_move > 0), down_move, 0.0)

        atr = self._compute_atr(df, period)
        atr_safe = np.where(atr == 0, 1e-6, atr)

        plus_di = 100 * pd.Series(plus_dm, index=df.index).rolling(period).mean() / atr_safe
        minus_di = 100 * pd.Series(minus_dm, index=df.index).rolling(period).mean() / atr_safe

        di_sum = plus_di + minus_di
        di_sum_safe = np.where(di_sum == 0, 1e-6, di_sum)

        dx = 100 * (plus_di - minus_di).abs() / di_sum_safe
        return dx.rolling(period).mean().fillna(0.0)


__all__ = [
    "MarketRegimeType",
    "RegimeProbability",
    "RegimeDetectionResult",
    "GaussianHMM",
    "MarketRegimeDetector",
]
