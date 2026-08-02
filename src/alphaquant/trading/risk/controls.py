"""
AlphaQuant AI - Risk Controls Module

Provides comprehensive risk management guardrails including pre-trade limit evaluations,
post-trade portfolio monitor, dynamic stop-loss/take-profit triggers, max drawdown protection,
and emergency KillSwitch mechanics.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from decimal import Decimal
from enum import Enum, auto
from typing import List, Optional, Dict

from alphaquant.domain.entities.order import Order
from alphaquant.domain.entities.portfolio import Portfolio
from alphaquant.shared.kernel.types import OrderSide, Symbol
from alphaquant.trading.portfolio.manager import PortfolioMetrics


class EngineRiskState(Enum):
    """Execution state controlled by Risk Controls."""

    NORMAL = auto()
    WARNING = auto()
    HALTED = auto()
    EMERGENCY_FLATTEN = auto()


@dataclass(slots=True)
class RiskEvaluationResult:
    """
    Result returned by risk evaluation rules.

    Attributes:
        passed: True if order or portfolio satisfies risk limits.
        state: Evaluated EngineRiskState.
        reasons: List of breach error descriptions.
        warnings: List of warning alerts.
    """

    passed: bool = True
    state: EngineRiskState = EngineRiskState.NORMAL
    reasons: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)

    def add_breach(self, reason: str, state: EngineRiskState = EngineRiskState.HALTED) -> None:
        """Add a risk limit breach failure."""
        self.passed = False
        self.reasons.append(reason)
        if state.value > self.state.value:
            self.state = state

    def add_warning(self, warning: str) -> None:
        """Add a risk warning alert."""
        self.warnings.append(warning)


class RiskRule(ABC):
    """Abstract interface for risk management evaluation rules."""

    def __init__(self, name: str) -> None:
        self.name = name

    @abstractmethod
    def evaluate(
        self,
        order: Optional[Order],
        portfolio: Portfolio,
        metrics: PortfolioMetrics,
    ) -> RiskEvaluationResult:
        """
        Evaluate risk rule against order and current portfolio state.

        Args:
            order: Optional Order being submitted (None for post-trade evaluation).
            portfolio: Active Portfolio aggregate root.
            metrics: Current PortfolioMetrics snapshot.

        Returns:
            RiskEvaluationResult detailing compliance and breach warnings.
        """
        ...


class MaxDrawdownRule(RiskRule):
    """Triggers HALTED state if portfolio drawdown exceeds maximum limit."""

    def __init__(self, max_drawdown_percent: float = 0.15) -> None:
        super().__init__(name="MaxDrawdownRule")
        self.max_drawdown = Decimal(str(max_drawdown_percent))

    def evaluate(
        self,
        order: Optional[Order],
        portfolio: Portfolio,
        metrics: PortfolioMetrics,
    ) -> RiskEvaluationResult:
        res = RiskEvaluationResult()
        if metrics.drawdown > self.max_drawdown:
            res.add_breach(
                reason=f"Current drawdown {metrics.drawdown:.2%} exceeds maximum allowed limit {self.max_drawdown:.2%}.",
                state=EngineRiskState.HALTED,
            )
        return res


class LeverageLimitRule(RiskRule):
    """Enforces upper limit on portfolio gross leverage."""

    def __init__(self, max_leverage: float = 2.0) -> None:
        super().__init__(name="LeverageLimitRule")
        self.max_leverage = Decimal(str(max_leverage))

    def evaluate(
        self,
        order: Optional[Order],
        portfolio: Portfolio,
        metrics: PortfolioMetrics,
    ) -> RiskEvaluationResult:
        res = RiskEvaluationResult()
        if metrics.leverage > self.max_leverage:
            res.add_breach(
                reason=f"Portfolio leverage {metrics.leverage:.2f} exceeds maximum threshold {self.max_leverage:.2f}.",
                state=EngineRiskState.WARNING if order is None else EngineRiskState.HALTED,
            )
        return res


class PositionLimitRule(RiskRule):
    """Restricts single asset position concentration relative to total NAV."""

    def __init__(self, max_position_weight: float = 0.25) -> None:
        super().__init__(name="PositionLimitRule")
        self.max_weight = Decimal(str(max_position_weight))

    def evaluate(
        self,
        order: Optional[Order],
        portfolio: Portfolio,
        metrics: PortfolioMetrics,
    ) -> RiskEvaluationResult:
        res = RiskEvaluationResult()
        if order is None:
            # Post-trade evaluation across existing positions
            if metrics.total_equity <= Decimal("0"):
                return res
            for sym, pos in portfolio.positions.items():
                pos_weight = pos.market_value / metrics.total_equity
                if pos_weight > self.max_weight:
                    res.add_warning(
                        f"Position {sym} weight {pos_weight:.2%} exceeds target concentration limit {self.max_weight:.2%}."
                    )
            return res

        # Pre-trade order evaluation
        if order.side != OrderSide.BUY:
            return res

        if metrics.total_equity <= Decimal("0"):
            return res

        est_price = order.price or Decimal("1.00")
        additional_val = order.quantity * est_price
        current_pos = portfolio.positions.get(order.symbol)
        current_val = current_pos.market_value if current_pos else Decimal("0")
        projected_val = current_val + additional_val

        projected_weight = projected_val / metrics.total_equity
        if projected_weight > self.max_weight:
            res.add_breach(
                reason=f"Order would result in position concentration {projected_weight:.2%} exceeding limit {self.max_weight:.2%} for {order.symbol}."
            )

        return res


class KillSwitch:
    """
    Emergency KillSwitch controller.

    Allows immediate engine halting and optional liquidation dispatch upon critical failures.
    """

    def __init__(self) -> None:
        self._state: EngineRiskState = EngineRiskState.NORMAL
        self._halt_reason: str = ""

    @property
    def is_active(self) -> bool:
        """True if KillSwitch is active and trading is halted."""
        return self._state in (EngineRiskState.HALTED, EngineRiskState.EMERGENCY_FLATTEN)

    @property
    def state(self) -> EngineRiskState:
        """Get current engine risk state."""
        return self._state

    @property
    def halt_reason(self) -> str:
        """Get halt reason message."""
        return self._halt_reason

    def trigger_halt(self, reason: str) -> None:
        """Trigger trading halt."""
        self._state = EngineRiskState.HALTED
        self._halt_reason = reason

    def trigger_emergency_flatten(self, reason: str) -> None:
        """Trigger emergency liquidation flatten."""
        self._state = EngineRiskState.EMERGENCY_FLATTEN
        self._halt_reason = reason

    def reset(self) -> None:
        """Reset KillSwitch back to NORMAL state."""
        self._state = EngineRiskState.NORMAL
        self._halt_reason = ""


class RiskControls:
    """
    Risk Controls Engine orchestrating risk rules and emergency KillSwitch.
    """

    def __init__(
        self,
        rules: Optional[List[RiskRule]] = None,
        kill_switch: Optional[KillSwitch] = None,
    ) -> None:
        self.rules: List[RiskRule] = rules if rules is not None else [
            MaxDrawdownRule(),
            LeverageLimitRule(),
            PositionLimitRule(),
        ]
        self.kill_switch: KillSwitch = kill_switch or KillSwitch()

    def evaluate_pre_trade(
        self,
        order: Order,
        portfolio: Portfolio,
        metrics: PortfolioMetrics,
    ) -> RiskEvaluationResult:
        """
        Evaluate pre-trade risk constraints.

        Args:
            order: Order being evaluated.
            portfolio: Portfolio entity.
            metrics: PortfolioMetrics snapshot.

        Returns:
            RiskEvaluationResult.
        """
        if self.kill_switch.is_active:
            res = RiskEvaluationResult()
            res.add_breach(
                reason=f"Trading is halted by KillSwitch: {self.kill_switch.halt_reason}",
                state=self.kill_switch.state,
            )
            return res

        combined = RiskEvaluationResult()
        for rule in self.rules:
            res = rule.evaluate(order, portfolio, metrics)
            if not res.passed:
                combined.passed = False
                combined.reasons.extend(res.reasons)
                if res.state.value > combined.state.value:
                    combined.state = res.state
            combined.warnings.extend(res.warnings)

        if not combined.passed and combined.state == EngineRiskState.HALTED:
            self.kill_switch.trigger_halt(reason="; ".join(combined.reasons))

        return combined

    def evaluate_post_trade(
        self,
        portfolio: Portfolio,
        metrics: PortfolioMetrics,
    ) -> RiskEvaluationResult:
        """
        Evaluate post-trade portfolio risk state.

        Args:
            portfolio: Portfolio entity.
            metrics: PortfolioMetrics snapshot.

        Returns:
            RiskEvaluationResult.
        """
        combined = RiskEvaluationResult()
        for rule in self.rules:
            res = rule.evaluate(None, portfolio, metrics)
            if not res.passed:
                combined.passed = False
                combined.reasons.extend(res.reasons)
                if res.state.value > combined.state.value:
                    combined.state = res.state
            combined.warnings.extend(res.warnings)

        if not combined.passed and combined.state == EngineRiskState.HALTED:
            self.kill_switch.trigger_halt(reason="; ".join(combined.reasons))

        return combined


__all__ = [
    "EngineRiskState",
    "RiskEvaluationResult",
    "RiskRule",
    "MaxDrawdownRule",
    "LeverageLimitRule",
    "PositionLimitRule",
    "KillSwitch",
    "RiskControls",
]
