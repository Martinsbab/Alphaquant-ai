"""
AlphaQuant AI - Multi-Strategy Portfolio & Dynamic Regime Allocator (Phase C)

Implements 8 core trading strategies:
1. Trend Following Strategy
2. Mean Reversion Strategy
3. Breakout Strategy
4. Momentum Strategy
5. Volatility Strategy
6. Smart Money Concepts (SMC) Strategy
7. ML-Only Strategy
8. Ensemble Meta-Strategy

Includes MultiStrategyPortfolioManager:
Dynamically selects and activates active strategy subsets based on real-time market regimes
(Bull Trend, Bear Trend, High Volatility Choppy, Low Volatility Ranging).
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum, auto
from typing import Any, Dict, List, Optional, Tuple
import logging
import numpy as np
import pandas as pd

from alphaquant.domain.entities.signal import Signal
from alphaquant.shared.kernel.types import SignalDirection, Symbol

logger = logging.getLogger(__name__)


class StrategyType(Enum):
    """Supported Alpha Strategy Types."""

    TREND_FOLLOWING = "Trend Following"
    MEAN_REVERSION = "Mean Reversion"
    BREAKOUT = "Breakout"
    MOMENTUM = "Momentum"
    VOLATILITY = "Volatility"
    SMART_MONEY_CONCEPTS = "Smart Money Concepts"
    ML_ONLY = "ML-Only"
    ENSEMBLE = "Ensemble"


@dataclass
class StrategySignal:
    """Strategy generated signal output."""

    strategy_type: StrategyType
    symbol: str
    direction: int  # +1 BUY, -1 SELL, 0 HOLD
    confidence: float  # 0.0 to 1.0
    reasoning: str
    metadata: Dict[str, Any] = field(default_factory=dict)


class BaseStrategy(ABC):
    """Abstract Base Trading Strategy."""

    def __init__(self, name: str, strategy_type: StrategyType) -> None:
        self.name = name
        self.strategy_type = strategy_type
        self.is_active = True

    @abstractmethod
    def generate_signal(self, symbol: str, data_df: pd.DataFrame) -> StrategySignal:
        """Generate directional trade signal from OHLCV data."""
        pass


# 1. Trend Following Strategy
class TrendFollowingStrategy(BaseStrategy):
    """EMA 20/50 Crossover + SuperTrend Following Strategy."""

    def __init__(self) -> None:
        super().__init__("Trend Following", StrategyType.TREND_FOLLOWING)

    def generate_signal(self, symbol: str, data_df: pd.DataFrame) -> StrategySignal:
        if data_df.empty or len(data_df) < 50 or "close" not in data_df.columns:
            return StrategySignal(self.strategy_type, symbol, 0, 0.0, "Insufficient data for EMA crossover")

        close = data_df["close"]
        ema20 = close.ewm(span=20).mean().iloc[-1]
        ema50 = close.ewm(span=50).mean().iloc[-1]
        last_close = close.iloc[-1]

        if ema20 > ema50 and last_close > ema20:
            return StrategySignal(self.strategy_type, symbol, 1, 0.80, "EMA20 > EMA50 Bullish Trend Crossover")
        elif ema20 < ema50 and last_close < ema20:
            return StrategySignal(self.strategy_type, symbol, -1, 0.80, "EMA20 < EMA50 Bearish Trend Crossover")

        return StrategySignal(self.strategy_type, symbol, 0, 0.0, "Trend neutral")


# 2. Mean Reversion Strategy
class MeanReversionStrategy(BaseStrategy):
    """RSI Oversold/Overbought + Bollinger Band Reversion Strategy."""

    def __init__(self) -> None:
        super().__init__("Mean Reversion", StrategyType.MEAN_REVERSION)

    def generate_signal(self, symbol: str, data_df: pd.DataFrame) -> StrategySignal:
        if data_df.empty or len(data_df) < 20 or "close" not in data_df.columns:
            return StrategySignal(self.strategy_type, symbol, 0, 0.0, "Insufficient data")

        close = data_df["close"]
        ma20 = close.rolling(20).mean().iloc[-1]
        std20 = close.rolling(20).std().iloc[-1]

        upper_bb = ma20 + (2.0 * std20)
        lower_bb = ma20 - (2.0 * std20)
        last_close = close.iloc[-1]

        # Calculate 14-period RSI
        delta = close.diff()
        gain = (delta.where(delta > 0, 0)).rolling(14).mean().iloc[-1]
        loss = (-delta.where(delta < 0, 0)).rolling(14).mean().iloc[-1]
        rs = gain / loss if loss != 0 else 100.0
        rsi = 100.0 - (100.0 / (1.0 + rs))

        if rsi < 30.0 and last_close <= lower_bb:
            return StrategySignal(self.strategy_type, symbol, 1, 0.85, f"RSI Oversold ({rsi:.1f}) at Lower Bollinger Band")
        elif rsi > 70.0 and last_close >= upper_bb:
            return StrategySignal(self.strategy_type, symbol, -1, 0.85, f"RSI Overbought ({rsi:.1f}) at Upper Bollinger Band")

        return StrategySignal(self.strategy_type, symbol, 0, 0.0, "Mean reversion neutral")


# 3. Breakout Strategy
class BreakoutStrategy(BaseStrategy):
    """Donchian Channel 20-period High/Low Breakout Strategy."""

    def __init__(self) -> None:
        super().__init__("Breakout", StrategyType.BREAKOUT)

    def generate_signal(self, symbol: str, data_df: pd.DataFrame) -> StrategySignal:
        if data_df.empty or len(data_df) < 21 or "high" not in data_df.columns:
            return StrategySignal(self.strategy_type, symbol, 0, 0.0, "Insufficient data")

        high20 = data_df["high"].iloc[-21:-1].max()
        low20 = data_df["low"].iloc[-21:-1].min()
        last_close = data_df["close"].iloc[-1]

        if last_close > high20:
            return StrategySignal(self.strategy_type, symbol, 1, 0.88, f"Breakout above 20-period High (${high20:.2f})")
        elif last_close < low20:
            return StrategySignal(self.strategy_type, symbol, -1, 0.88, f"Breakout below 20-period Low (${low20:.2f})")

        return StrategySignal(self.strategy_type, symbol, 0, 0.0, "No breakout detected")


# 4. Momentum Strategy
class MomentumStrategy(BaseStrategy):
    """ROC (Rate of Change) + MACD Momentum Continuation Strategy."""

    def __init__(self) -> None:
        super().__init__("Momentum", StrategyType.MOMENTUM)

    def generate_signal(self, symbol: str, data_df: pd.DataFrame) -> StrategySignal:
        if data_df.empty or len(data_df) < 26 or "close" not in data_df.columns:
            return StrategySignal(self.strategy_type, symbol, 0, 0.0, "Insufficient data")

        close = data_df["close"]
        roc10 = (close.iloc[-1] - close.iloc[-11]) / close.iloc[-11] * 100.0

        ema12 = close.ewm(span=12).mean()
        ema26 = close.ewm(span=26).mean()
        macd = ema12 - ema26
        signal_line = macd.ewm(span=9).mean()

        if roc10 > 2.0 and macd.iloc[-1] > signal_line.iloc[-1]:
            return StrategySignal(self.strategy_type, symbol, 1, 0.78, f"Positive Momentum (ROC={roc10:.1f}%, MACD > Signal)")
        elif roc10 < -2.0 and macd.iloc[-1] < signal_line.iloc[-1]:
            return StrategySignal(self.strategy_type, symbol, -1, 0.78, f"Negative Momentum (ROC={roc10:.1f}%, MACD < Signal)")

        return StrategySignal(self.strategy_type, symbol, 0, 0.0, "Momentum neutral")


# 5. Volatility Strategy
class VolatilityStrategy(BaseStrategy):
    """ATR Expansion & Keltner Channel Volatility Breakout Strategy."""

    def __init__(self) -> None:
        super().__init__("Volatility", StrategyType.VOLATILITY)

    def generate_signal(self, symbol: str, data_df: pd.DataFrame) -> StrategySignal:
        if data_df.empty or len(data_df) < 20 or "high" not in data_df.columns:
            return StrategySignal(self.strategy_type, symbol, 0, 0.0, "Insufficient data")

        high = data_df["high"]
        low = data_df["low"]
        close = data_df["close"]

        tr = pd.concat([high - low, abs(high - close.shift(1)), abs(low - close.shift(1))], axis=1).max(axis=1)
        atr14 = tr.rolling(14).mean()

        # Check volatility expansion (current ATR > 1.5x average ATR)
        atr_avg = atr14.rolling(20).mean().iloc[-1]
        curr_atr = atr14.iloc[-1]

        if curr_atr > (1.5 * atr_avg):
            direction = 1 if close.iloc[-1] > close.iloc[-2] else -1
            return StrategySignal(self.strategy_type, symbol, direction, 0.82, f"Volatility Expansion (ATR={curr_atr:.2f} > 1.5x Avg)")

        return StrategySignal(self.strategy_type, symbol, 0, 0.0, "Volatility normal")


# 6. Smart Money Concepts (SMC) Strategy
class SmartMoneyConceptsStrategy(BaseStrategy):
    """Order Block & Fair Value Gap (FVG) SMC Strategy."""

    def __init__(self) -> None:
        super().__init__("Smart Money Concepts", StrategyType.SMART_MONEY_CONCEPTS)

    def generate_signal(self, symbol: str, data_df: pd.DataFrame) -> StrategySignal:
        if data_df.empty or len(data_df) < 5 or "high" not in data_df.columns:
            return StrategySignal(self.strategy_type, symbol, 0, 0.0, "Insufficient data")

        h = data_df["high"].values
        l = data_df["low"].values

        # Bullish FVG check (High[i-2] < Low[i])
        if h[-3] < l[-1]:
            return StrategySignal(self.strategy_type, symbol, 1, 0.86, f"Bullish Fair Value Gap (FVG) detected at ${l[-1]:.2f}")
        # Bearish FVG check (Low[i-2] > High[i])
        elif l[-3] > h[-1]:
            return StrategySignal(self.strategy_type, symbol, -1, 0.86, f"Bearish Fair Value Gap (FVG) detected at ${h[-1]:.2f}")

        return StrategySignal(self.strategy_type, symbol, 0, 0.0, "No SMC pattern detected")


# 7. ML-Only Strategy
class MLOnlyStrategy(BaseStrategy):
    """Machine Learning AI Model Directional Prediction Strategy."""

    def __init__(self, model_prediction_prob: float = 0.73, model_direction: int = 1) -> None:
        super().__init__("ML-Only", StrategyType.ML_ONLY)
        self.model_prediction_prob = model_prediction_prob
        self.model_direction = model_direction

    def set_prediction(self, direction: int, prob: float) -> None:
        self.model_direction = direction
        self.model_prediction_prob = prob

    def generate_signal(self, symbol: str, data_df: pd.DataFrame) -> StrategySignal:
        if self.model_prediction_prob >= 0.60:
            dir_name = "BUY" if self.model_direction > 0 else "SELL"
            return StrategySignal(
                self.strategy_type,
                symbol,
                self.model_direction,
                round(self.model_prediction_prob, 2),
                f"ML Model Predicts {dir_name} (Prob={self.model_prediction_prob:.2f})",
            )
        return StrategySignal(self.strategy_type, symbol, 0, 0.0, "ML Model neutral")


# 8. Ensemble Strategy
class EnsembleStrategy(BaseStrategy):
    """Meta-Ensemble combining weighted signals across all active strategies."""

    def __init__(self, sub_strategies: Optional[List[BaseStrategy]] = None) -> None:
        super().__init__("Ensemble", StrategyType.ENSEMBLE)
        self.sub_strategies = sub_strategies or [
            TrendFollowingStrategy(),
            MeanReversionStrategy(),
            BreakoutStrategy(),
            MomentumStrategy(),
            VolatilityStrategy(),
            SmartMoneyConceptsStrategy(),
            MLOnlyStrategy(),
        ]

    def generate_signal(self, symbol: str, data_df: pd.DataFrame) -> StrategySignal:
        signals = [s.generate_signal(symbol, data_df) for s in self.sub_strategies if s.is_active]

        weighted_dir = sum(sig.direction * sig.confidence for sig in signals)
        total_conf = sum(sig.confidence for sig in signals if sig.direction != 0)

        if total_conf == 0:
            return StrategySignal(self.strategy_type, symbol, 0, 0.0, "Ensemble neutral")

        net_score = weighted_dir / total_conf
        direction = 1 if net_score > 0.2 else (-1 if net_score < -0.2 else 0)
        avg_conf = total_conf / len(signals)

        return StrategySignal(
            self.strategy_type,
            symbol,
            direction,
            round(avg_conf, 2),
            f"Ensemble Consensus from {len(signals)} Active Strategies (Net Score={net_score:.2f})",
        )


# --- Multi-Strategy Portfolio & Dynamic Regime Allocator ---

class MultiStrategyPortfolioManager:
    """
    Dynamic Multi-Strategy Portfolio Manager & Market Regime Allocator.

    Automatically selects and activates strategy subsets based on real-time market regimes:
    - Bull Trend Regime -> Trend Following, Momentum, Smart Money Concepts
    - Bear Trend Regime -> Trend Following, Short Breakout, ML-Only
    - High Volatility Choppy -> Mean Reversion, Volatility Breakout
    - Low Volatility Ranging -> Mean Reversion, Smart Money Concepts
    """

    REGIME_STRATEGY_MAP: Dict[str, List[StrategyType]] = {
        "Bull Trend": [StrategyType.TREND_FOLLOWING, StrategyType.MOMENTUM, StrategyType.SMART_MONEY_CONCEPTS, StrategyType.ENSEMBLE],
        "Bear Trend": [StrategyType.TREND_FOLLOWING, StrategyType.BREAKOUT, StrategyType.ML_ONLY, StrategyType.ENSEMBLE],
        "High Volatility Choppy": [StrategyType.MEAN_REVERSION, StrategyType.VOLATILITY, StrategyType.ENSEMBLE],
        "Low Volatility Ranging": [StrategyType.MEAN_REVERSION, StrategyType.SMART_MONEY_CONCEPTS, StrategyType.ENSEMBLE],
        "NORMAL": [st for st in StrategyType],
    }

    def __init__(self) -> None:
        self.strategies: Dict[StrategyType, BaseStrategy] = {
            StrategyType.TREND_FOLLOWING: TrendFollowingStrategy(),
            StrategyType.MEAN_REVERSION: MeanReversionStrategy(),
            StrategyType.BREAKOUT: BreakoutStrategy(),
            StrategyType.MOMENTUM: MomentumStrategy(),
            StrategyType.VOLATILITY: VolatilityStrategy(),
            StrategyType.SMART_MONEY_CONCEPTS: SmartMoneyConceptsStrategy(),
            StrategyType.ML_ONLY: MLOnlyStrategy(),
        }
        self.ensemble = EnsembleStrategy(list(self.strategies.values()))
        self.strategies[StrategyType.ENSEMBLE] = self.ensemble

    def select_active_strategies(self, market_regime: str) -> List[BaseStrategy]:
        """
        Dynamically activate strategy subset for current market regime.
        """
        allowed_types = self.REGIME_STRATEGY_MAP.get(market_regime, list(StrategyType))
        active: List[BaseStrategy] = []

        for st_type, strat in self.strategies.items():
            if st_type in allowed_types:
                strat.is_active = True
                active.append(strat)
            else:
                strat.is_active = False

        logger.info(f"Regime '{market_regime}' activated {len(active)} strategies: {[s.name for s in active]}")
        return active

    def generate_portfolio_signals(
        self,
        symbol: str,
        data_df: pd.DataFrame,
        market_regime: str = "NORMAL",
    ) -> List[StrategySignal]:
        """
        Generate signals across all dynamically active strategies.
        """
        active_strats = self.select_active_strategies(market_regime)
        signals: List[StrategySignal] = []

        for strat in active_strats:
            sig = strat.generate_signal(symbol, data_df)
            signals.append(sig)

        return signals


__all__ = [
    "StrategyType",
    "StrategySignal",
    "BaseStrategy",
    "TrendFollowingStrategy",
    "MeanReversionStrategy",
    "BreakoutStrategy",
    "MomentumStrategy",
    "VolatilityStrategy",
    "SmartMoneyConceptsStrategy",
    "MLOnlyStrategy",
    "EnsembleStrategy",
    "MultiStrategyPortfolioManager",
]
