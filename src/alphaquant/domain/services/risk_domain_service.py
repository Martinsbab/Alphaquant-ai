"""
AlphaQuant AI - Risk Domain Service

Domain service for evaluating portfolio risk limits and order pre-trade rules.
"""

from __future__ import annotations

from decimal import Decimal
from typing import List, Optional

from alphaquant.domain.entities.order import Order
from alphaquant.domain.entities.portfolio import Portfolio
from alphaquant.domain.exceptions.domain_exceptions import RiskLimitViolationError
from alphaquant.shared.kernel.types import OrderSide, Symbol


class RiskDomainService:
    """
    Domain service evaluating pre-trade and portfolio-level risk limits.
    """

    def __init__(
        self,
        max_position_size_pct: float = 0.25,
        max_portfolio_leverage: float = 2.0,
        max_drawdown_limit: float = 0.20,
    ) -> None:
        """
        Initialize RiskDomainService with configured threshold parameters.

        Args:
            max_position_size_pct: Max allowed weight for any single asset position (0.25 = 25%).
            max_portfolio_leverage: Max allowed gross leverage ratio.
            max_drawdown_limit: Max allowed portfolio drawdown threshold (0.20 = 20%).
        """
        self.max_position_size_pct = max_position_size_pct
        self.max_portfolio_leverage = max_portfolio_leverage
        self.max_drawdown_limit = max_drawdown_limit

    def validate_pre_trade_order(self, portfolio: Portfolio, order: Order) -> None:
        """
        Validate an order against risk rules prior to submission.

        Args:
            portfolio: Associated portfolio.
            order: Proposed order entity.

        Raises:
            RiskLimitViolationError: If order breaches risk constraints.
        """
        total_equity = float(portfolio.total_equity.amount)
        if total_equity <= 0:
            raise RiskLimitViolationError(
                limit_name="MinEquity",
                current_value=total_equity,
                limit_value=0.0,
                message="Portfolio total equity must be positive to trade.",
            )

        # Estimate post-trade position value
        est_price = float(order.price) if order.price else 0.0
        if est_price == 0.0:
            existing = portfolio.get_position(order.symbol)
            if existing:
                est_price = float(existing.current_price)

        if est_price > 0.0:
            added_value = float(order.quantity) * est_price
            existing_pos = portfolio.get_position(order.symbol)
            current_pos_val = float(existing_pos.market_value.amount) if existing_pos else 0.0

            if order.side == OrderSide.BUY:
                new_pos_val = current_pos_val + added_value
            else:
                new_pos_val = abs(current_pos_val - added_value)

            post_weight = new_pos_val / total_equity
            if post_weight > self.max_position_size_pct:
                raise RiskLimitViolationError(
                    limit_name="MaxPositionSize",
                    current_value=post_weight,
                    limit_value=self.max_position_size_pct,
                    message=(
                        f"Order for symbol '{order.symbol}' results in position weight "
                        f"{post_weight:.2%}, exceeding max limit {self.max_position_size_pct:.2%}."
                    ),
                )

    def check_portfolio_risk(self, portfolio: Portfolio) -> List[str]:
        """
        Check all active positions and equity in portfolio for risk limit breaches.

        Args:
            portfolio: Portfolio to evaluate.

        Returns:
            List of breach description warning strings.
        """
        warnings: List[str] = []
        total_equity = float(portfolio.total_equity.amount)
        if total_equity <= 0:
            warnings.append("Portfolio total equity is non-positive.")
            return warnings

        # Position concentration checks
        weights = portfolio.get_allocation_weights()
        for sym, weight in weights.items():
            if weight > self.max_position_size_pct:
                warnings.append(
                    f"Position concentration warning: '{sym}' weight is {weight:.2%}, "
                    f"exceeding threshold {self.max_position_size_pct:.2%}."
                )

        # Leverage check
        positions_val = float(portfolio.total_positions_value.amount)
        leverage = positions_val / total_equity
        if leverage > self.max_portfolio_leverage:
            warnings.append(
                f"Leverage warning: portfolio leverage is {leverage:.2f}x, "
                f"exceeding max limit {self.max_portfolio_leverage:.2f}x."
            )

        return warnings
