"""
AlphaQuant AI - Institutional Trading Decision Engine Pipeline

Executes multi-stage trade signal synthesis following Clean Architecture:
Signal Aggregator -> Confidence Scoring -> Conflict Resolution -> Market Context -> Risk Context -> Execution Decision.
"""

from __future__ import annotations

import time
import uuid
from dataclasses import dataclass, field
from enum import Enum, auto
from typing import Any, Dict, List, Optional, Tuple, Union

import numpy as np
import pandas as pd


class DecisionAction(Enum):
    """Trading action directive."""

    BUY = auto()
    SELL = auto()
    HOLD = auto()
    CLOSE_ALL = auto()

    def __str__(self) -> str:
        return self.name


class ExecutionUrgency(Enum):
    """Execution urgency level for order routing."""

    LOW = auto()        # Passive TWAP / Limit orders
    MEDIUM = auto()     # Adaptive Market / Limit orders
    HIGH = auto()       # Immediate Sweep / Aggressive Market orders
    KILL = auto()       # Emergency Liquidate & Cancel


@dataclass(frozen=True, slots=True)
class SignalInput:
    """
    Individual raw signal input from a strategy or signal generator.

    Attributes:
        signal_id: Unique signal identifier.
        symbol: Ticker or asset symbol.
        direction: Direction (+1 for BUY, -1 for SELL, 0 for NEUTRAL).
        weight: Signal rule weight/importance (default 1.0).
        timestamp: Unix timestamp when signal was emitted.
        raw_score: Raw signal score (-1.0 to +1.0).
        strategy_name: Source strategy identifier.
        metadata: Optional metadata dictionary.
    """

    signal_id: str
    symbol: str
    direction: int
    weight: float = 1.0
    timestamp: float = field(default_factory=time.time)
    raw_score: float = 0.0
    strategy_name: str = "UnknownStrategy"
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class AggregatedSignal:
    """Aggregated multi-signal summary for a single asset."""

    symbol: str
    net_direction: int
    aggregated_score: float
    total_weight: float
    signal_count: int
    contributing_signals: List[SignalInput]


@dataclass(frozen=True, slots=True)
class ConfidenceScore:
    """Multi-factor confidence scoring breakdown."""

    overall_confidence: float  # 0.0 to 1.0
    agreement_score: float     # Signal consensus agreement ratio (0.0 to 1.0)
    weight_score: float        # Sum of contributing weights factor
    quality_score: float       # Market/signal quality factor


@dataclass(frozen=True, slots=True)
class ResolvedConflict:
    """Conflict resolution result across opposing signals."""

    symbol: str
    action: DecisionAction
    conflict_detected: bool
    net_score: float
    resolution_method: str
    reason: str


@dataclass(frozen=True, slots=True)
class MarketContext:
    """Real-time market regime and liquidity environment state."""

    regime: str = "NORMAL"               # TRENDING_BULL, TRENDING_BEAR, RANGING, HIGH_VOLATILITY
    adx: float = 25.0
    atr: float = 1.5
    spread_bps: float = 5.0
    is_liquid: bool = True
    volatility_cluster: str = "MEDIUM"


@dataclass(frozen=True, slots=True)
class RiskContext:
    """Portfolio risk, drawdown, and capacity state."""

    available_cash: float = 100000.0
    current_drawdown: float = 0.0
    current_position_size: float = 0.0
    max_position_size: float = 10000.0
    kill_switch_active: bool = False
    max_drawdown_limit: float = 0.20


@dataclass(frozen=True, slots=True)
class ExecutionDecision:
    """Final output execution decision directive."""

    decision_id: str
    symbol: str
    action: DecisionAction
    target_size: float
    confidence: float
    urgency: ExecutionUrgency
    reasoning: List[str]
    created_at: float = field(default_factory=time.time)


# --- Pipeline Stage Implementations ---

class SignalAggregator:
    """Stage 1: Aggregate multiple signals with time-decay and weights."""

    def aggregate(self, signals: List[SignalInput], decay_half_life_secs: float = 300.0) -> Dict[str, AggregatedSignal]:
        """Aggregate signals grouped by symbol."""
        grouped: Dict[str, List[SignalInput]] = {}
        for s in signals:
            grouped.setdefault(s.symbol, []).append(s)

        now = time.time()
        aggregated: Dict[str, AggregatedSignal] = {}

        for symbol, sig_list in grouped.items():
            weighted_sum = 0.0
            total_w = 0.0

            for sig in sig_list:
                age = max(0.0, now - sig.timestamp)
                decay = 0.5 ** (age / decay_half_life_secs) if decay_half_life_secs > 0 else 1.0
                effective_weight = sig.weight * decay

                weighted_sum += sig.direction * abs(sig.raw_score) * effective_weight
                total_w += effective_weight

            net_score = (weighted_sum / total_w) if total_w > 0 else 0.0
            net_score = max(-1.0, min(1.0, net_score))

            if net_score > 0.1:
                net_dir = 1
            elif net_score < -0.1:
                net_dir = -1
            else:
                net_dir = 0

            aggregated[symbol] = AggregatedSignal(
                symbol=symbol,
                net_direction=net_dir,
                aggregated_score=round(net_score, 4),
                total_weight=round(total_w, 4),
                signal_count=len(sig_list),
                contributing_signals=sig_list,
            )

        return aggregated


class ConfidenceScorer:
    """Stage 2: Evaluate multi-factor confidence scores."""

    def compute_confidence(self, agg: AggregatedSignal) -> ConfidenceScore:
        """Compute consensus agreement and weight confidence."""
        if agg.signal_count == 0 or agg.total_weight == 0:
            return ConfidenceScore(0.0, 0.0, 0.0, 0.0)

        # Agreement score: ratio of signals agreeing with net_direction
        agree_weight = sum(s.weight for s in agg.contributing_signals if s.direction == agg.net_direction)
        agreement_ratio = agree_weight / agg.total_weight if agg.total_weight > 0 else 0.0

        # Weight score: logarithmic scaling of total weight
        weight_score = min(1.0, np.log1p(agg.total_weight) / np.log1p(10.0))

        # Overall confidence score
        overall = agreement_ratio * 0.6 + weight_score * 0.4

        return ConfidenceScore(
            overall_confidence=round(overall, 4),
            agreement_score=round(agreement_ratio, 4),
            weight_score=round(weight_score, 4),
            quality_score=round(abs(agg.aggregated_score), 4),
        )


class ConflictResolver:
    """Stage 3: Resolve opposing signals (BUY vs SELL)."""

    def resolve(self, agg: AggregatedSignal, confidence: ConfidenceScore) -> ResolvedConflict:
        """Resolve opposing signal directions via weighted consensus."""
        buy_weight = sum(s.weight for s in agg.contributing_signals if s.direction > 0)
        sell_weight = sum(s.weight for s in agg.contributing_signals if s.direction < 0)

        has_conflict = (buy_weight > 0) and (sell_weight > 0)

        if has_conflict:
            net_score = agg.aggregated_score
            if abs(net_score) < 0.2:
                return ResolvedConflict(
                    symbol=agg.symbol,
                    action=DecisionAction.HOLD,
                    conflict_detected=True,
                    net_score=net_score,
                    resolution_method="NETTING_HOLD",
                    reason="Opposing BUY and SELL signals neutralized net exposure.",
                )

        if agg.net_direction > 0:
            act = DecisionAction.BUY
        elif agg.net_direction < 0:
            act = DecisionAction.SELL
        else:
            act = DecisionAction.HOLD

        return ResolvedConflict(
            symbol=agg.symbol,
            action=act,
            conflict_detected=has_conflict,
            net_score=agg.aggregated_score,
            resolution_method="MAJORITY_CONSENSUS",
            reason=f"Resolved to {act.name} with net score {agg.aggregated_score:.2f}.",
        )


class MarketContextEvaluator:
    """Stage 4: Adjust decision based on market regime, ADX, ATR, and liquidity."""

    def evaluate(
        self,
        conflict_res: ResolvedConflict,
        confidence: ConfidenceScore,
        mkt_context: MarketContext,
    ) -> Tuple[DecisionAction, float, List[str]]:
        """Adjust action and confidence based on market context filters."""
        reasoning: List[str] = [conflict_res.reason]
        action = conflict_res.action
        adjusted_conf = confidence.overall_confidence

        # Filter out illiquid assets or extreme bid-ask spreads
        if not mkt_context.is_liquid or mkt_context.spread_bps > 30.0:
            action = DecisionAction.HOLD
            adjusted_conf *= 0.2
            reasoning.append(f"Market Context Filter: High spread ({mkt_context.spread_bps:.1f} bps) or illiquid market.")
            return action, adjusted_conf, reasoning

        # Regime Alignment check
        if action == DecisionAction.BUY and mkt_context.regime == "TRENDING_BEAR":
            adjusted_conf *= 0.5
            reasoning.append("Market Context Warning: Counter-trend BUY signal in TRENDING_BEAR regime.")
        elif action == DecisionAction.SELL and mkt_context.regime == "TRENDING_BULL":
            adjusted_conf *= 0.5
            reasoning.append("Market Context Warning: Counter-trend SELL signal in TRENDING_BULL regime.")
        elif mkt_context.regime == "HIGH_VOLATILITY":
            adjusted_conf *= 0.8
            reasoning.append("Market Context Adjustment: High volatility regime scaling applied.")

        return action, adjusted_conf, reasoning


class RiskContextEvaluator:
    """Stage 5: Enforce portfolio risk limits, drawdown caps, and kill switches."""

    def evaluate(
        self,
        symbol: str,
        action: DecisionAction,
        confidence: float,
        risk_context: RiskContext,
    ) -> Tuple[DecisionAction, float, List[str]]:
        """Enforce risk rules and compute target position size."""
        reasoning: List[str] = []

        # 1. Kill Switch check
        if risk_context.kill_switch_active or risk_context.current_drawdown >= risk_context.max_drawdown_limit:
            reasoning.append(f"Risk Override: Kill Switch active or Max Drawdown limit reached ({risk_context.current_drawdown:.1%}).")
            return DecisionAction.CLOSE_ALL, 0.0, reasoning

        if action == DecisionAction.HOLD:
            return DecisionAction.HOLD, 0.0, ["Action is HOLD; zero position change."]

        # 2. Position Sizing calculation
        base_size = risk_context.max_position_size * confidence
        target_size = min(base_size, risk_context.available_cash * 0.95)

        if target_size <= 0:
            return DecisionAction.HOLD, 0.0, ["Insufficient available cash for target position size."]

        reasoning.append(f"Risk Context Approved: Target position size calculated as ${target_size:,.2f}.")
        return action, target_size, reasoning


class DecisionEngine:
    """
    Main Decision Engine Pipeline Orchestrator.
    """

    def __init__(self) -> None:
        self.aggregator = SignalAggregator()
        self.confidence_scorer = ConfidenceScorer()
        self.conflict_resolver = ConflictResolver()
        self.market_evaluator = MarketContextEvaluator()
        self.risk_evaluator = RiskContextEvaluator()

    def process_pipeline(
        self,
        signals: List[SignalInput],
        market_context: Optional[MarketContext] = None,
        risk_context: Optional[RiskContext] = None,
    ) -> List[ExecutionDecision]:
        """
        Execute complete 6-stage decision pipeline.

        Pipeline Stages:
        Signal Aggregator -> Confidence Scoring -> Conflict Resolution -> Market Context -> Risk Context -> Execution Decision.
        """
        if not signals:
            return []

        mkt_ctx = market_context or MarketContext()
        risk_ctx = risk_context or RiskContext()

        # 1. Signal Aggregator
        aggregated_signals = self.aggregator.aggregate(signals)

        decisions: List[ExecutionDecision] = []

        for symbol, agg in aggregated_signals.items():
            # 2. Confidence Scoring
            confidence = self.confidence_scorer.compute_confidence(agg)

            # 3. Conflict Resolution
            conflict_res = self.conflict_resolver.resolve(agg, confidence)

            # 4. Market Context
            action_mkt, conf_mkt, reasoning_mkt = self.market_evaluator.evaluate(conflict_res, confidence, mkt_ctx)

            # 5. Risk Context
            action_final, target_size, reasoning_risk = self.risk_evaluator.evaluate(symbol, action_mkt, conf_mkt, risk_ctx)

            # 6. Execution Decision
            all_reasoning = reasoning_mkt + reasoning_risk

            # Determine urgency
            if action_final == DecisionAction.CLOSE_ALL:
                urgency = ExecutionUrgency.KILL
            elif conf_mkt >= 0.80:
                urgency = ExecutionUrgency.HIGH
            elif conf_mkt >= 0.50:
                urgency = ExecutionUrgency.MEDIUM
            else:
                urgency = ExecutionUrgency.LOW

            decision = ExecutionDecision(
                decision_id=str(uuid.uuid4()),
                symbol=symbol,
                action=action_final,
                target_size=round(target_size, 2),
                confidence=round(conf_mkt, 4),
                urgency=urgency,
                reasoning=all_reasoning,
            )
            decisions.append(decision)

        return decisions


__all__ = [
    "DecisionAction",
    "ExecutionUrgency",
    "SignalInput",
    "AggregatedSignal",
    "ConfidenceScore",
    "ResolvedConflict",
    "MarketContext",
    "RiskContext",
    "ExecutionDecision",
    "SignalAggregator",
    "ConfidenceScorer",
    "ConflictResolver",
    "MarketContextEvaluator",
    "RiskContextEvaluator",
    "DecisionEngine",
]
