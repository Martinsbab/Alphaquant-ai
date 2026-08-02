"""
AlphaQuant AI - Backtesting Portfolio Tracker

Tracks cash, positions, unrealized/realized PnL, and equity curve evolution during backtest simulation.
"""

from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
from typing import Dict, List, Optional
import logging
import pandas as pd

from alphaquant.domain.entities.position import Position

logger = logging.getLogger(__name__)


class BacktestPortfolio:
    """
    Portfolio state tracker for backtesting simulations.

    Attributes:
        initial_capital: Starting cash balance.
        currency: Base portfolio currency (default: 'USD').
    """

    def __init__(self, initial_capital: Decimal = Decimal("100000.00"), currency: str = "USD") -> None:
        if initial_capital <= Decimal("0"):
            raise ValueError("initial_capital must be positive")
        self.initial_capital = initial_capital
        self.cash_balance = initial_capital
        self.currency = currency
        self.positions: Dict[str, Position] = {}
        self.equity_history: Dict[datetime, Decimal] = {}

    def get_position(self, symbol: str) -> Optional[Position]:
        """Get active position for a ticker symbol."""
        return self.positions.get(symbol.upper())

    def update_position(
        self,
        symbol: str,
        quantity_delta: Decimal,
        fill_price: Decimal,
        side: str = "BUY",
    ) -> Position:
        """
        Update position balance and average entry price following a trade fill.

        Args:
            symbol: Ticker symbol.
            quantity_delta: Transacted quantity.
            fill_price: Fill execution price.
            side: 'BUY' or 'SELL'.

        Returns:
            Updated Position entity.
        """
        sym = symbol.upper()
        current_pos = self.positions.get(sym)

        if side.upper() == "BUY":
            cost = quantity_delta * fill_price
            self.cash_balance -= cost

            if current_pos is None or current_pos.quantity == Decimal("0"):
                new_pos = Position(
                    portfolio_id="backtest_portfolio",
                    symbol=sym,
                    quantity=quantity_delta,
                    average_entry_price=fill_price,
                    current_price=fill_price,
                )
            else:
                total_qty = current_pos.quantity + quantity_delta
                new_avg = ((current_pos.quantity * current_pos.average_entry_price) + cost) / total_qty
                new_pos = Position(
                    portfolio_id="backtest_portfolio",
                    symbol=sym,
                    quantity=total_qty,
                    average_entry_price=new_avg,
                    current_price=fill_price,
                )
            self.positions[sym] = new_pos
            return new_pos

        elif side.upper() == "SELL":
            proceeds = quantity_delta * fill_price
            self.cash_balance += proceeds

            if current_pos is None:
                raise ValueError(f"Cannot sell position {sym} without active holding")

            rem_qty = current_pos.quantity - quantity_delta
            if rem_qty <= Decimal("0"):
                del self.positions[sym]
                return Position(
                    portfolio_id="backtest_portfolio",
                    symbol=sym,
                    quantity=Decimal("0"),
                    average_entry_price=fill_price,
                    current_price=fill_price,
                )
            else:
                new_pos = Position(
                    portfolio_id="backtest_portfolio",
                    symbol=sym,
                    quantity=rem_qty,
                    average_entry_price=current_pos.average_entry_price,
                    current_price=fill_price,
                )
                self.positions[sym] = new_pos
                return new_pos

        else:
            raise ValueError(f"Invalid side '{side}'")

    def update_market_prices(self, current_prices: Dict[str, Decimal]) -> None:
        """Update current mark-to-market prices for all positions."""
        for sym, price in current_prices.items():
            if sym.upper() in self.positions:
                pos = self.positions[sym.upper()]
                pos.update_price(price)

    def calculate_total_equity(self) -> Decimal:
        """Calculate total portfolio equity (cash balance + market value of holdings)."""
        positions_value = sum(
            (pos.quantity * pos.current_price) for pos in self.positions.values()
        )
        return self.cash_balance + positions_value

    def record_equity(self, timestamp: datetime) -> Decimal:
        """Record current equity at a specific timestamp snapshot."""
        equity = self.calculate_total_equity()
        self.equity_history[timestamp] = equity
        return equity

    def get_equity_series(self) -> pd.Series:
        """Get equity history as a pandas Series."""
        if not self.equity_history:
            return pd.Series(dtype=float)
        series = pd.Series({k: float(v) for k, v in self.equity_history.items()})
        return series.sort_index()


__all__ = ["BacktestPortfolio"]
