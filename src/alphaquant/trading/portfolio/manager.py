"""
AlphaQuant AI - Portfolio Manager Module

Coordinates real-time portfolio accounting, position tracking, mark-to-market pricing,
PnL attribution, performance metrics, and target weight rebalancing order generation.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Dict, List, Optional

from alphaquant.domain.entities.order import Order
from alphaquant.domain.entities.portfolio import Portfolio
from alphaquant.domain.entities.position import Position
from alphaquant.domain.entities.signal import Signal
from alphaquant.domain.entities.trade import Trade
from alphaquant.shared.kernel.types import (
    Currency,
    OrderSide,
    OrderType,
    PortfolioId,
    SignalDirection,
    Symbol,
    Timestamp,
    now_utc,
)
from alphaquant.shared.kernel.utils import round_price, round_quantity


@dataclass(frozen=True, slots=True)
class PortfolioMetrics:
    """
    Financial snapshot of portfolio performance metrics.

    Attributes:
        total_equity: Total portfolio Net Asset Value (NAV).
        cash_balance: Unallocated cash balance.
        positions_value: Aggregate mark-to-market market value of positions.
        unrealized_pnl: Open floating profits/losses across all active positions.
        realized_pnl: Accumulated realized profits/losses from closed trades.
        leverage: Gross portfolio leverage ratio (positions_value / total_equity).
        peak_equity: Highest recorded NAV for drawdown computation.
        drawdown: Current percentage drawdown from peak.
        timestamp: Metric snapshot timestamp.
    """

    total_equity: Decimal
    cash_balance: Decimal
    positions_value: Decimal
    unrealized_pnl: Decimal
    realized_pnl: Decimal
    leverage: Decimal
    peak_equity: Decimal
    drawdown: Decimal
    timestamp: Timestamp = field(default_factory=lambda: Timestamp(now_utc()))


class PortfolioManager:
    """
    Real-time Portfolio Manager component.

    Tracks active aggregate root `Portfolio`, maintains symbol prices, calculates
    mark-to-market valuations, and translates strategy target allocation signals
    into actionable discrete Order requests.
    """

    def __init__(self, portfolio: Portfolio) -> None:
        self.portfolio: Portfolio = portfolio
        self._market_prices: Dict[Symbol, Decimal] = {}
        self._peak_equity: Decimal = portfolio.total_equity.amount

    @property
    def cash_balance(self) -> Decimal:
        """Get available cash balance."""
        return self.portfolio.cash_balance

    @property
    def total_equity(self) -> Decimal:
        """Get aggregate mark-to-market portfolio value."""
        return self.portfolio.total_equity.amount

    def update_market_price(self, symbol: Symbol, price: Decimal) -> None:
        """
        Update current market price for a symbol and mark positions to market.

        Args:
            symbol: Asset symbol.
            price: Latest market price.
        """
        if price <= Decimal("0"):
            raise ValueError(f"Market price must be positive, got {price}")

        self._market_prices[symbol] = price
        pos = self.portfolio.positions.get(symbol)
        if pos is not None:
            pos.current_price = price

        current_equity = self.portfolio.total_equity.amount
        if current_equity > self._peak_equity:
            self._peak_equity = current_equity

    def update_market_prices(self, prices: Dict[Symbol, Decimal]) -> None:
        """
        Bulk update market prices.

        Args:
            prices: Dictionary of symbol to price.
        """
        for sym, price in prices.items():
            if price > Decimal("0"):
                self.update_market_price(sym, price)

    def process_trade(self, trade: Trade) -> None:
        """
        Apply executed trade fill to update position state and cash balance.

        Args:
            trade: Executed Trade entity.
        """
        self.portfolio.apply_execution(
            symbol=trade.symbol,
            side=trade.side,
            quantity=trade.quantity,
            price=trade.price,
            commission=trade.commission.amount,
        )
        self.update_market_price(trade.symbol, trade.price)

    def get_metrics(self) -> PortfolioMetrics:
        """
        Compute real-time portfolio metrics snapshot.

        Returns:
            PortfolioMetrics object.
        """
        eq = self.portfolio.total_equity.amount
        cash = self.portfolio.cash_balance
        pos_val = self.portfolio.total_positions_value.amount
        unrealized = self.portfolio.unrealized_pnl.amount
        realized = self.portfolio.realized_pnl.amount

        leverage = (pos_val / eq) if eq > Decimal("0") else Decimal("0")

        if self._peak_equity > Decimal("0"):
            dd = (self._peak_equity - eq) / self._peak_equity
        else:
            dd = Decimal("0")

        return PortfolioMetrics(
            total_equity=round_price(eq),
            cash_balance=round_price(cash),
            positions_value=round_price(pos_val),
            unrealized_pnl=round_price(unrealized),
            realized_pnl=round_price(realized),
            leverage=round_price(leverage),
            peak_equity=round_price(self._peak_equity),
            drawdown=round_price(dd),
        )

    def generate_rebalance_orders(
        self,
        signals: List[Signal],
        min_order_value: Decimal = Decimal("10.00"),
    ) -> List[Order]:
        """
        Convert target allocation signals into explicit rebalancing orders.

        Args:
            signals: Incoming strategy Signal domain entities.
            min_order_value: Minimum monetary threshold to filter out tiny order noise.

        Returns:
            List of generated Order aggregate roots ready for validation and execution.
        """
        generated_orders: List[Order] = []
        nav = self.portfolio.total_equity.amount

        if nav <= Decimal("0"):
            return generated_orders

        for signal in signals:
            if signal.is_expired():
                continue

            symbol = signal.symbol
            price = signal.price or self._market_prices.get(symbol)
            if price is None or price <= Decimal("0"):
                continue

            target_weight = signal.target_weight or Decimal("0.05")
            if signal.direction == SignalDirection.FLAT:
                target_weight = Decimal("0")
            elif signal.direction == SignalDirection.SHORT:
                target_weight = -abs(target_weight)

            # Target position value
            target_value = nav * target_weight
            target_quantity = round_quantity(target_value / price)

            # Current position
            current_pos = self.portfolio.positions.get(symbol)
            current_quantity = current_pos.quantity if current_pos else Decimal("0")

            qty_diff = target_quantity - current_quantity
            if abs(qty_diff * price) < min_order_value:
                continue

            side = OrderSide.BUY if qty_diff > Decimal("0") else OrderSide.SELL
            order_qty = abs(qty_diff)

            order = Order(
                portfolio_id=self.portfolio.id,
                symbol=symbol,
                side=side,
                order_type=OrderType.MARKET,
                quantity=order_qty,
                price=price,
                strategy_id=signal.strategy_id,
            )
            generated_orders.append(order)

        return generated_orders


__all__ = [
    "PortfolioMetrics",
    "PortfolioManager",
]
