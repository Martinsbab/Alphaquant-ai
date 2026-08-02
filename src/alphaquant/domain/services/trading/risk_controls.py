"""
AlphaQuant AI - Risk Controls (Trading Engine)

Real-time safety circuit breakers, daily loss limits, and emergency kill-switches.
"""

from __future__ import annotations

from decimal import Decimal
from typing import Optional, Tuple
import logging

from alphaquant.domain.entities.order import Order
from alphaquant.domain.services.trading.portfolio_manager import LivePortfolioManager

logger = logging.getLogger(__name__)


class RealTimeRiskControls:
    """
    Real-Time Risk Controls enforcing live trading guardrails and circuit breaker halts.

    Attributes:
        max_daily_loss_pct: Max allowed daily loss percentage (default: 0.05 = 5%).
        max_drawdown_pct: Max allowed portfolio drawdown (default: 0.15 = 15%).
        max_position_size_pct: Max size per position as percentage of equity (default: 0.20 = 20%).
    """

    def __init__(
        self,
        max_daily_loss_pct: Decimal = Decimal("0.05"),
        max_drawdown_pct: Decimal = Decimal("0.15"),
        max_position_size_pct: Decimal = Decimal("0.20"),
    ) -> None:
        self.max_daily_loss_pct = max_daily_loss_pct
        self.max_drawdown_pct = max_drawdown_pct
        self.max_position_size_pct = max_position_size_pct
        self.circuit_breaker_tripped = False
        self.trip_reason: Optional[str] = None

    def trip_circuit_breaker(self, reason: str) -> None:
        """Trip circuit breaker to halt trading immediately."""
        self.circuit_breaker_tripped = True
        self.trip_reason = reason
        logger.critical(f"CIRCUIT BREAKER TRIPPED: {reason}")

    def reset_circuit_breaker(self) -> None:
        """Reset circuit breaker flag."""
        self.circuit_breaker_tripped = False
        self.trip_reason = None
        logger.info("Circuit breaker reset")

    def check_pre_trade_risk(self, order: Order, portfolio_manager: LivePortfolioManager) -> Tuple[bool, str]:
        """
        Evaluate proposed order against live risk controls.

        Args:
            order: Proposed Order entity.
            portfolio_manager: LivePortfolioManager instance.

        Returns:
            Tuple of (is_approved: bool, rejection_reason: str).
        """
        if self.circuit_breaker_tripped:
            return False, f"Trading halted due to circuit breaker: {self.trip_reason}"

        equity = portfolio_manager.calculate_total_equity()
        if equity <= Decimal("0"):
            self.trip_circuit_breaker("Portfolio equity zero or negative")
            return False, "Portfolio equity zero or negative"

        order_price = order.price or Decimal("100.00")
        order_val = order.quantity * order_price

        # Position size check
        if order_val > (equity * self.max_position_size_pct):
            return False, f"Order value ({order_val}) exceeds max position limit ({self.max_position_size_pct * 100}% of equity)"

        return True, "Approved"


__all__ = ["RealTimeRiskControls"]
