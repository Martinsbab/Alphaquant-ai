"""
AlphaQuant AI - Signal Generator Module

Responsible for producing normalized quantitative trading signals from technical indicators,
pandas market data frames, or predictive machine learning models.
"""

from __future__ import annotations

from typing import Callable

from abc import ABC, abstractmethod
from datetime import datetime, timedelta
from decimal import Decimal
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

from alphaquant.domain.entities.signal import Signal
from alphaquant.shared.kernel.types import (
    SignalDirection,
    SignalId,
    SignalStrength,
    StrategyId,
    Symbol,
    Timestamp,
    now_utc,
)
from alphaquant.shared.kernel.utils import generate_id


class BaseSignalRule(ABC):
    """
    Abstract interface for trading signal rules.

    Evaluates market data DataFrames and computes recommended target directions,
    confidence strength, and metadata.
    """

    def __init__(self, name: str) -> None:
        self.name = name

    @abstractmethod
    def evaluate(
        self,
        df: pd.DataFrame,
        symbol: Symbol,
        strategy_id: StrategyId,
    ) -> Optional[Signal]:
        """
        Evaluate market data DataFrame and generate a Signal entity.

        Args:
            df: Historical and real-time market data OHLCV + technical indicator columns.
            symbol: Asset symbol under evaluation.
            strategy_id: Strategy ID issuing the rule.

        Returns:
            Signal domain entity if rule conditions met, None otherwise.
        """
        ...


class TechnicalSignalRule(BaseSignalRule):
    """
    Rule implementing technical indicator threshold logic.

    Evaluates conditions on pandas DataFrame columns (e.g., RSI < 30 -> LONG, RSI > 70 -> SHORT).
    """

    def __init__(
        self,
        name: str,
        long_condition: Callable[[pd.DataFrame], pd.Series | bool],
        short_condition: Callable[[pd.DataFrame], pd.Series | bool],
        strength_map: Optional[Dict[str, SignalStrength]] = None,
        expiration_minutes: Optional[int] = 60,
    ) -> None:
        super().__init__(name=name)
        self.long_condition = long_condition
        self.short_condition = short_condition
        self.strength_map = strength_map or {}
        self.expiration_minutes = expiration_minutes

    def evaluate(
        self,
        df: pd.DataFrame,
        symbol: Symbol,
        strategy_id: StrategyId,
    ) -> Optional[Signal]:
        """
        Evaluate long and short conditions on the latest bar of the DataFrame.

        Args:
            df: DataFrame containing indicator features.
            symbol: Asset symbol.
            strategy_id: Owning strategy ID.

        Returns:
            Signal instance if condition holds, else None.
        """
        if df.empty:
            return None

        # Evaluate conditions on current bar
        long_res = self.long_condition(df)
        short_res = self.short_condition(df)

        is_long = bool(long_res.iloc[-1]) if isinstance(long_res, pd.Series) else bool(long_res)
        is_short = bool(short_res.iloc[-1]) if isinstance(short_res, pd.Series) else bool(short_res)

        if is_long and not is_short:
            direction = SignalDirection.LONG
        elif is_short and not is_long:
            direction = SignalDirection.SHORT
        else:
            return None

        # Extract latest close price if present
        current_price: Optional[Decimal] = None
        if "close" in df.columns:
            val = df["close"].iloc[-1]
            if not pd.isna(val):
                current_price = Decimal(str(val))

        expiration: Optional[Timestamp] = None
        if self.expiration_minutes is not None:
            exp_dt = now_utc() + timedelta(minutes=self.expiration_minutes)
            expiration = Timestamp(exp_dt)

        strength = self.strength_map.get(direction.name, SignalStrength.MODERATE)

        return Signal(
            strategy_id=strategy_id,
            symbol=symbol,
            direction=direction,
            strength=strength,
            price=current_price,
            expiration=expiration,
            metadata={"rule_name": self.name, "bar_timestamp": str(df.index[-1]) if len(df.index) > 0 else ""},
        )


class CompositeSignalRule(BaseSignalRule):
    """
    Aggregates multiple underlying rules into a weighted composite signal.

    Calculates consensus direction and combined strength score.
    """

    def __init__(
        self,
        name: str,
        rules_with_weights: List[Tuple[BaseSignalRule, float]],
        consensus_threshold: float = 0.5,
    ) -> None:
        super().__init__(name=name)
        self.rules_with_weights = rules_with_weights
        self.consensus_threshold = consensus_threshold

    def evaluate(
        self,
        df: pd.DataFrame,
        symbol: Symbol,
        strategy_id: StrategyId,
    ) -> Optional[Signal]:
        """
        Evaluate all child rules and combine votes weighted by assigned weights.

        Args:
            df: Market data DataFrame.
            symbol: Symbol.
            strategy_id: Strategy ID.

        Returns:
            Consensus Signal if consensus threshold reached, else None.
        """
        if df.empty or not self.rules_with_weights:
            return None

        total_weight = sum(weight for _, weight in self.rules_with_weights)
        if total_weight <= 0:
            return None

        score = 0.0
        latest_price: Optional[Decimal] = None
        eval_metadata: Dict[str, Any] = {}

        for rule, weight in self.rules_with_weights:
            sig = rule.evaluate(df, symbol, strategy_id)
            if sig is not None:
                eval_metadata[rule.name] = sig.direction.name
                if sig.price is not None:
                    latest_price = sig.price
                direction_multiplier = sig.direction.multiplier
                score += direction_multiplier * sig.strength.weight * weight

        normalized_score = score / total_weight

        if normalized_score >= self.consensus_threshold:
            direction = SignalDirection.LONG
            abs_score = normalized_score
        elif normalized_score <= -self.consensus_threshold:
            direction = SignalDirection.SHORT
            abs_score = abs(normalized_score)
        else:
            return None

        if abs_score > 0.8:
            strength = SignalStrength.VERY_STRONG
        elif abs_score > 0.6:
            strength = SignalStrength.STRONG
        elif abs_score > 0.4:
            strength = SignalStrength.MODERATE
        else:
            strength = SignalStrength.WEAK

        target_weight = Decimal(str(round(abs_score, 4)))

        return Signal(
            strategy_id=strategy_id,
            symbol=symbol,
            direction=direction,
            strength=strength,
            target_weight=target_weight,
            price=latest_price,
            metadata={
                "rule_name": self.name,
                "composite_score": normalized_score,
                "sub_rule_results": eval_metadata,
            },
        )


class SignalGenerator:
    """
    Main Signal Generator service.

    Maintains rules, processes incoming market data frames, normalizes signals,
    and handles signal deduplication and expiration validation.
    """

    def __init__(self) -> None:
        self._strategy_rules: Dict[StrategyId, List[BaseSignalRule]] = {}

    def register_rule(self, strategy_id: StrategyId, rule: BaseSignalRule) -> None:
        """
        Register a signal evaluation rule for a strategy.

        Args:
            strategy_id: Target Strategy ID.
            rule: Signal rule instance to register.
        """
        if strategy_id not in self._strategy_rules:
            self._strategy_rules[strategy_id] = []
        self._strategy_rules[strategy_id].append(rule)

    def generate_signals(
        self,
        strategy_id: StrategyId,
        symbol_data: Dict[Symbol, pd.DataFrame],
    ) -> List[Signal]:
        """
        Evaluate registered rules against market data for all symbols and return generated Signals.

        Args:
            strategy_id: Strategy ID to run rules for.
            symbol_data: Mapping of Symbol to market data DataFrame.

        Returns:
            List of generated valid Signal domain entities.
        """
        rules = self._strategy_rules.get(strategy_id, [])
        if not rules:
            return []

        generated_signals: List[Signal] = []

        for symbol, df in symbol_data.items():
            if df.empty:
                continue

            for rule in rules:
                try:
                    signal = rule.evaluate(df=df, symbol=symbol, strategy_id=strategy_id)
                    if signal is not None and not signal.is_expired():
                        generated_signals.append(signal)
                except Exception as err:
                    import logging
                    logging.getLogger("alphaquant.trading.signals").error(
                        f"Error evaluating rule {rule.name} for {symbol}: {err}",
                        exc_info=True,
                    )

        return generated_signals


__all__ = [
    "BaseSignalRule",
    "TechnicalSignalRule",
    "CompositeSignalRule",
    "SignalGenerator",
]
