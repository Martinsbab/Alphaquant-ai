"""
AlphaQuant AI - Institutional Decision Intelligence Engine Pipeline

Executes 7-Stage Multi-Factor Trade Synthesis:
Prediction -> Confidence -> Market Regime -> HTF Trend -> News Filter -> Risk Filter -> Portfolio Exposure -> Decision (BUY/SELL/HOLD).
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
class PredictionInput:
    """
    ML Model Prediction Input.

    Attributes:
        symbol: Ticker symbol (e.g. 'EUR/USD').
        direction: Direction (+1 for BUY, -1 for SELL).
        probability: Model prediction confidence probability (e.g. 0.73).
        model_id: ML model identifier.
        raw_score: Raw directional score.
    """

    symbol: str
    direction: int
    probability: float
    model_id: str = "ML_Model_v1"
    raw_score: float = 0.0


@dataclass(frozen=True, slots=True)
class HTFTrendContext:
    """Higher Timeframe Trend Filter Context (e.g. H4/D1 Trend)."""

    trend_direction: int = 1      # +1 Uptrend, -1 Downtrend, 0 Sideways
    timeframe: str = "D1"
    ema200_aligned: bool = True
    adx: float = 28.0


@dataclass(frozen=True, slots=True)
class NewsFilterContext:
    """High-Impact News Release Filter Context."""

    is_news_active: bool = False
    event_title: str = "None"
    impact_level: str = "NONE"   # CRITICAL, HIGH, MEDIUM, NONE
    minutes_to_release: int = 999


@dataclass(frozen=True, slots=True)
class ExposureContext:
    """Portfolio Exposure & Margin Capacity Context."""

    current_gross_exposure_pct: float = 25.0
    max_gross_exposure_pct: float = 100.0
    margin_utilization_pct: float = 20.0
    max_margin_utilization_pct: float = 70.0


@dataclass(frozen=True, slots=True)
class SignalInput:
    """Individual raw signal input."""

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
    """Aggregated multi-signal summary."""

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
    agreement_score: float
    weight_score: float
    quality_score: float


@dataclass(frozen=True, slots=True)
class ResolvedConflict:
    """Conflict resolution result."""

    symbol: str
    action: DecisionAction
    conflict_detected: bool
    net_score: float
    resolution_method: str
    reason: str


@dataclass(frozen=True, slots=True)
class MarketContext:
    """Real-time market regime state."""

    regime: str = "NORMAL"               # TRENDING_BULL, TRENDING_BEAR, RANGING, HIGH_VOLATILITY
    adx: float = 25.0
    atr: float = 1.5
    spread_bps: float = 5.0
    is_liquid: bool = True
    volatility_cluster: str = "MEDIUM"


@dataclass(frozen=True, slots=True)
class RiskContext:
    """Portfolio risk state."""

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


@dataclass
class DecisionPipelineResult:
    """
    7-Stage Decision Intelligence Pipeline Output Summary.
    """

    decision_id: str
    symbol: str
    final_decision: DecisionAction
    prediction_prob: float
    confidence_passed: bool
    regime_passed: bool
    htf_trend_passed: bool
    news_filter_passed: bool
    risk_filter_passed: bool
    exposure_filter_passed: bool
    target_size: float
    urgency: ExecutionUrgency
    rejection_stage: Optional[str]
    stage_reasoning: List[str]


# --- Pipeline Stage Evaluators ---

class SignalAggregator:
    def aggregate(self, signals: List[SignalInput], decay_half_life_secs: float = 300.0) -> Dict[str, AggregatedSignal]:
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
    def compute_confidence(self, agg: AggregatedSignal) -> ConfidenceScore:
        if agg.signal_count == 0 or agg.total_weight == 0:
            return ConfidenceScore(0.0, 0.0, 0.0, 0.0)

        agree_weight = sum(s.weight for s in agg.contributing_signals if s.direction == agg.net_direction)
        agreement_ratio = agree_weight / agg.total_weight if agg.total_weight > 0 else 0.0

        weight_score = min(1.0, np.log1p(agg.total_weight) / np.log1p(10.0))
        overall = agreement_ratio * 0.6 + weight_score * 0.4

        return ConfidenceScore(
            overall_confidence=round(overall, 4),
            agreement_score=round(agreement_ratio, 4),
            weight_score=round(weight_score, 4),
            quality_score=round(abs(agg.aggregated_score), 4),
        )


class ConflictResolver:
    def resolve(self, agg: AggregatedSignal, confidence: ConfidenceScore) -> ResolvedConflict:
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
    def evaluate(
        self,
        conflict_res: ResolvedConflict,
        confidence: ConfidenceScore,
        mkt_context: MarketContext,
    ) -> Tuple[DecisionAction, float, List[str]]:
        reasoning: List[str] = [conflict_res.reason]
        action = conflict_res.action
        adjusted_conf = confidence.overall_confidence

        if not mkt_context.is_liquid or mkt_context.spread_bps > 30.0:
            action = DecisionAction.HOLD
            adjusted_conf *= 0.2
            reasoning.append(f"Market Context Filter: High spread ({mkt_context.spread_bps:.1f} bps) or illiquid market.")
            return action, adjusted_conf, reasoning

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
    def evaluate(
        self,
        symbol: str,
        action: DecisionAction,
        confidence: float,
        risk_context: RiskContext,
    ) -> Tuple[DecisionAction, float, List[str]]:
        reasoning: List[str] = []

        if risk_context.kill_switch_active or risk_context.current_drawdown >= risk_context.max_drawdown_limit:
            reasoning.append(f"Risk Override: Kill Switch active or Max Drawdown limit reached ({risk_context.current_drawdown:.1%}).")
            return DecisionAction.CLOSE_ALL, 0.0, reasoning

        if action == DecisionAction.HOLD:
            return DecisionAction.HOLD, 0.0, ["Action is HOLD; zero position change."]

        base_size = risk_context.max_position_size * confidence
        target_size = min(base_size, risk_context.available_cash * 0.95)

        if target_size <= 0:
            return DecisionAction.HOLD, 0.0, ["Insufficient available cash for target position size."]

        reasoning.append(f"Risk Context Approved: Target position size calculated as ${target_size:,.2f}.")
        return action, target_size, reasoning


class DecisionEngine:
    """
    7-Stage Institutional Decision Intelligence Engine.

    Pipeline Architecture:
    Prediction -> Confidence -> Market Regime -> HTF Trend -> News Filter -> Risk Filter -> Exposure -> Decision
    """

    def __init__(self, min_confidence_threshold: float = 0.60) -> None:
        self.min_confidence_threshold = min_confidence_threshold
        self.aggregator = SignalAggregator()
        self.confidence_scorer = ConfidenceScorer()
        self.conflict_resolver = ConflictResolver()
        self.market_evaluator = MarketContextEvaluator()
        self.risk_evaluator = RiskContextEvaluator()

    def process_prediction(
        self,
        prediction: PredictionInput,
        market_context: Optional[MarketContext] = None,
        htf_context: Optional[HTFTrendContext] = None,
        news_context: Optional[NewsFilterContext] = None,
        risk_context: Optional[RiskContext] = None,
        exposure_context: Optional[ExposureContext] = None,
    ) -> DecisionPipelineResult:
        """
        Execute 7-stage decision intelligence pipeline for ML model prediction.
        """
        mkt = market_context or MarketContext()
        htf = htf_context or HTFTrendContext()
        news = news_context or NewsFilterContext()
        risk = risk_context or RiskContext()
        exp = exposure_context or ExposureContext()

        reasoning: List[str] = [
            f"Prediction Received: Direction={prediction.direction} (+1 BUY / -1 SELL), Prob={prediction.probability:.2f}."
        ]

        # Stage 1: Confidence Filter
        conf_passed = prediction.probability >= self.min_confidence_threshold
        if not conf_passed:
            reasoning.append(f"Stage 1 Rejected: Confidence ({prediction.probability:.2f}) < Threshold ({self.min_confidence_threshold:.2f}).")
            return self._build_result(
                prediction.symbol, DecisionAction.HOLD, prediction.probability,
                False, False, False, False, False, False, 0.0, ExecutionUrgency.LOW, "Confidence Filter", reasoning
            )
        reasoning.append(f"Stage 1 Approved: Confidence ({prediction.probability:.2f}) >= Threshold.")

        # Stage 2: Market Regime Filter
        regime_passed = True
        if prediction.direction > 0 and mkt.regime == "TRENDING_BEAR":
            regime_passed = False
            reasoning.append("Stage 2 Rejected: Cannot BUY during TRENDING_BEAR regime.")
        elif prediction.direction < 0 and mkt.regime == "TRENDING_BULL":
            regime_passed = False
            reasoning.append("Stage 2 Rejected: Cannot SELL during TRENDING_BULL regime.")
        if not regime_passed:
            return self._build_result(
                prediction.symbol, DecisionAction.HOLD, prediction.probability,
                True, False, False, False, False, False, 0.0, ExecutionUrgency.LOW, "Market Regime Filter", reasoning
            )
        reasoning.append(f"Stage 2 Approved: Market Regime ({mkt.regime}) aligned.")

        # Stage 3: Higher Timeframe Trend Filter
        htf_passed = True
        if prediction.direction > 0 and htf.trend_direction < 0:
            htf_passed = False
            reasoning.append(f"Stage 3 Rejected: Counter-trend BUY against HTF ({htf.timeframe}) Downtrend.")
        elif prediction.direction < 0 and htf.trend_direction > 0:
            htf_passed = False
            reasoning.append(f"Stage 3 Rejected: Counter-trend SELL against HTF ({htf.timeframe}) Uptrend.")
        if not htf_passed:
            return self._build_result(
                prediction.symbol, DecisionAction.HOLD, prediction.probability,
                True, True, False, False, False, False, 0.0, ExecutionUrgency.LOW, "HTF Trend Filter", reasoning
            )
        reasoning.append(f"Stage 3 Approved: HTF Trend ({htf.timeframe}) aligned.")

        # Stage 4: News Filter
        news_passed = not (news.is_news_active and news.impact_level in ("CRITICAL", "HIGH"))
        if not news_passed:
            reasoning.append(f"Stage 4 Rejected: High-impact news event active ({news.event_title}).")
            return self._build_result(
                prediction.symbol, DecisionAction.HOLD, prediction.probability,
                True, True, True, False, False, False, 0.0, ExecutionUrgency.LOW, "News Filter", reasoning
            )
        reasoning.append("Stage 4 Approved: No conflicting high-impact news active.")

        # Stage 5: Risk Filter
        risk_passed = not risk.kill_switch_active and risk.current_drawdown < risk.max_drawdown_limit
        if not risk_passed:
            reasoning.append(f"Stage 5 Rejected: Kill Switch active or Max Drawdown limit ({risk.current_drawdown:.1%}) reached.")
            return self._build_result(
                prediction.symbol, DecisionAction.CLOSE_ALL, prediction.probability,
                True, True, True, True, False, False, 0.0, ExecutionUrgency.KILL, "Risk Filter", reasoning
            )
        reasoning.append("Stage 5 Approved: Portfolio risk limits satisfied.")

        # Stage 6: Portfolio Exposure Filter
        exposure_passed = (
            exp.current_gross_exposure_pct < exp.max_gross_exposure_pct
            and exp.margin_utilization_pct < exp.max_margin_utilization_pct
        )
        if not exposure_passed:
            reasoning.append(f"Stage 6 Rejected: Exposure limit ({exp.current_gross_exposure_pct:.1f}%) or Margin utilization limit ({exp.margin_utilization_pct:.1f}%) exceeded.")
            return self._build_result(
                prediction.symbol, DecisionAction.HOLD, prediction.probability,
                True, True, True, True, True, False, 0.0, ExecutionUrgency.LOW, "Portfolio Exposure Filter", reasoning
            )
        reasoning.append("Stage 6 Approved: Portfolio exposure & margin capacity verified.")

        # Stage 7: Decision Synthesis
        action = DecisionAction.BUY if prediction.direction > 0 else DecisionAction.SELL
        target_size = min(risk.max_position_size * prediction.probability, risk.available_cash * 0.95)
        urgency = ExecutionUrgency.HIGH if prediction.probability >= 0.80 else ExecutionUrgency.MEDIUM
        reasoning.append(f"Stage 7 Decision Finalized: {action.name} {prediction.symbol} (Target Size: ${target_size:,.2f}, Urgency: {urgency.name}).")

        return self._build_result(
            prediction.symbol, action, prediction.probability,
            True, True, True, True, True, True, round(target_size, 2), urgency, None, reasoning
        )

    def _build_result(
        self,
        symbol: str,
        action: DecisionAction,
        prob: float,
        conf_p: bool,
        reg_p: bool,
        htf_p: bool,
        news_p: bool,
        risk_p: bool,
        exp_p: bool,
        size: float,
        urgency: ExecutionUrgency,
        rejection_stage: Optional[str],
        reasoning: List[str],
    ) -> DecisionPipelineResult:
        return DecisionPipelineResult(
            decision_id=str(uuid.uuid4()),
            symbol=symbol,
            final_decision=action,
            prediction_prob=prob,
            confidence_passed=conf_p,
            regime_passed=reg_p,
            htf_trend_passed=htf_p,
            news_filter_passed=news_p,
            risk_filter_passed=risk_p,
            exposure_filter_passed=exp_p,
            target_size=size,
            urgency=urgency,
            rejection_stage=rejection_stage,
            stage_reasoning=reasoning,
        )

    def process_pipeline(
        self,
        signals: List[SignalInput],
        market_context: Optional[MarketContext] = None,
        risk_context: Optional[RiskContext] = None,
    ) -> List[ExecutionDecision]:
        """Backward-compatible multi-signal pipeline orchestrator."""
        if not signals:
            return []

        mkt_ctx = market_context or MarketContext()
        risk_ctx = risk_context or RiskContext()
        aggregated_signals = self.aggregator.aggregate(signals)
        decisions: List[ExecutionDecision] = []

        for symbol, agg in aggregated_signals.items():
            confidence = self.confidence_scorer.compute_confidence(agg)
            conflict_res = self.conflict_resolver.resolve(agg, confidence)
            action_mkt, conf_mkt, reasoning_mkt = self.market_evaluator.evaluate(conflict_res, confidence, mkt_ctx)
            action_final, target_size, reasoning_risk = self.risk_evaluator.evaluate(symbol, action_mkt, conf_mkt, risk_ctx)
            all_reasoning = reasoning_mkt + reasoning_risk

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
    "PredictionInput",
    "HTFTrendContext",
    "NewsFilterContext",
    "ExposureContext",
    "SignalInput",
    "AggregatedSignal",
    "ConfidenceScore",
    "ResolvedConflict",
    "MarketContext",
    "RiskContext",
    "ExecutionDecision",
    "DecisionPipelineResult",
    "SignalAggregator",
    "ConfidenceScorer",
    "ConflictResolver",
    "MarketContextEvaluator",
    "RiskContextEvaluator",
    "DecisionEngine",
]
