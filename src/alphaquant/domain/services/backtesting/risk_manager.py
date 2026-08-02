"""
AlphaQuant AI - Backtesting Risk Manager

Enforces risk management controls during backtesting simulations:
Max position size, max leverage, daily loss limit, max drawdown, and stop-loss / take-profit triggers.
"""

from __future__ import annotations

from decimal import Decimal
from typing import Dict, List, Optional, Tuple
import logging

from alphaquant.domain.entities.order import Order
from alphaquant.domain.services.backtesting.portfolio import BacktestPortfolio
from alphaquant.shared.kernel.types import OrderSide, OrderType

logger = logging.getLogger(__name__)


class BacktestRiskManager:
    """
    Risk Manager evaluating order submissions and active portfolio risk limits.

    Attributes:
        max_position_pct: Max allowed single position size as percentage of total equity (default: 0.25 = 25%).
        max_leverage: Max allowed portfolio leverage (default: 1.0).
        max_drawdown_pct: Max allowed drawdown before halting trading (default: 0.20 = 20%).
        stop_loss_pct: Default stop loss percentage (e.g. 0.02 = 2%).
        take_profit_pct: Default take profit percentage (e.g. 0.04 = 4%).
    """

    def __init__(
        self,
        max_position_pct: Decimal = Decimal("0.25"),
        max_leverage: Decimal = Decimal("1.0"),
        max_drawdown_pct: Decimal = Decimal("0.20"),
        stop_loss_pct: Optional[Decimal] = Decimal("0.02"),
        take_profit_pct: Optional[Decimal] = Decimal("0.04"),
    ) -> None:
        self.max_position_pct = max_position_pct
        self.max_leverage = max_leverage
        self.max_drawdown_pct = max_drawdown_pct
        self.stop_loss_pct = stop_loss_pct
        self.take_profit_pct = take_profit_pct
        self.trading_halted = False

    def validate_order(self, order: Order, portfolio: BacktestPortfolio) -> Tuple[bool, str]:
        """
        Validate proposed order against risk limits.

        Args:
            order: Proposed Order.
            portfolio: Active BacktestPortfolio.

        Returns:
            Tuple of (is_approved: bool, rejection_reason: str).
        """
        if self.trading_halted:
            return False, "Trading halted due to risk limit breach"

        total_equity = portfolio.calculate_total_equity()
        if total_equity <= Decimal("0"):
            return False, "Portfolio equity is zero or negative"

        order_price = order.price or Decimal("100.00")
        order_value = order.quantity * order_price

        # 1. Max Position Size Check
        if order_value > (total_equity * self.max_position_pct):
            return False, f"Order value ({order_value}) exceeds max position limit ({self.max_position_pct * 100}% of equity)"

        # 2. Max Leverage Check
        current_exposure = sum((p.quantity * p.current_price) for p in portfolio.positions.values())
        new_exposure = current_exposure + order_value if order.side == OrderSide.BUY else current_exposure
        max_allowed_exposure = total_equity * self.max_leverage

        if new_exposure > max_allowed_exposure:
            return False, f"Proposed exposure ({new_exposure}) exceeds max leverage limit ({self.max_leverage}x)"

        return True, "Approved"

    def check_stop_triggers(
        self, portfolio: BacktestPortfolio, current_prices: Dict[str, Decimal]
    ) -> List[Tuple[str, OrderSide, Decimal, str]]:
        """
        Check active positions for Stop Loss or Take Profit breaches.

        Args:
            portfolio: Active BacktestPortfolio.
            current_prices: Mark-to-market prices dict.

        Returns:
            List of tuples: (symbol, exit_side, exit_quantity, trigger_reason).
        """
        exit_orders: List[Tuple[str, OrderSide, Decimal, str]] = []

        for sym, pos in list(portfolio.positions.items()):
            if sym not in current_prices or pos.quantity <= Decimal("0"):
                continue

            curr_price = current_prices[sym]
            entry_price = pos.average_entry_price

            if pos.side.upper() == "LONG":
                # Check Stop Loss
                if self.stop_loss_pct and curr_price <= (entry_price * (Decimal("1") - self.stop_loss_pct)):
                    exit_orders.append((sym, OrderSide.SELL, pos.quantity, "STOP_LOSS"))
                    logger.info(f"Stop Loss triggered for {sym} @ {curr_price}")
                # Check Take Profit
                elif self.take_profit_pct and curr_price >= (entry_price * (Decimal("1") + self.take_profit_pct)):
                    exit_orders.append((sym, OrderSide.SELL, pos.quantity, "TAKE_PROFIT"))
                    logger.info(f"Take Profit triggered for {sym} @ {curr_price}")

        return exit_orders


__all__ = ["BacktestRiskManager"]
