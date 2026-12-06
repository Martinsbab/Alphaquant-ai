"""
AlphaQuant AI - Sprint 11 Advanced Backtesting Portfolio Simulation Tracker

Tracks full portfolio accounting state beyond basic profits:
- Balance & Equity
- Unrealized P/L & Realized P/L
- Peak Equity, Current Drawdown ($ / %), and Max Drawdown (%)
- Gross & Net Exposure (Long / Short Notional & % of Equity)
- Sector & Currency Exposure Breakdown (%)
- Used Margin, Free Margin, and Margin Utilization (%)
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from decimal import Decimal
from typing import Dict, List, Optional, Tuple
import logging
import pandas as pd

from alphaquant.domain.entities.position import Position

logger = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True)
class PortfolioSnapshot:
    """
    Complete portfolio simulation snapshot holding all 8 tracked portfolio metrics.

    Attributes:
        timestamp: Snapshot datetime.
        balance: Realized cash balance + realized PnL.
        equity: Total liquidatable equity (Balance + Unrealized PnL).
        unrealized_pnl: Mark-to-market open positions PnL.
        realized_pnl: Cumulative realized PnL from closed positions.
        peak_equity: Highest equity achieved to date.
        drawdown_amount: Dollar drawdown from peak equity.
        drawdown_pct: Percentage drawdown from peak equity.
        max_drawdown_pct: Maximum percentage drawdown experienced.
        long_exposure: Total notional value of LONG positions.
        short_exposure: Total notional value of SHORT positions.
        gross_exposure: Gross notional exposure (Long + Short).
        net_exposure: Net notional exposure (Long - Short).
        gross_exposure_pct: Gross exposure as a percentage of Equity.
        net_exposure_pct: Net exposure as a percentage of Equity.
        used_margin: Total initial margin tied in open positions.
        free_margin: Unencumbered equity available for new positions.
        margin_utilization_pct: Margin utilization percentage (Used Margin / Equity).
        sector_exposure: Gross exposure percentage breakdown by sector.
        currency_exposure: Gross exposure percentage breakdown by currency.
    """

    timestamp: datetime
    balance: float
    equity: float
    unrealized_pnl: float
    realized_pnl: float
    peak_equity: float
    drawdown_amount: float
    drawdown_pct: float
    max_drawdown_pct: float
    long_exposure: float
    short_exposure: float
    gross_exposure: float
    net_exposure: float
    gross_exposure_pct: float
    net_exposure_pct: float
    used_margin: float
    free_margin: float
    margin_utilization_pct: float
    sector_exposure: Dict[str, float]
    currency_exposure: Dict[str, float]


class BacktestPortfolio:
    """
    Institutional Portfolio Simulation Engine.

    Tracks 8 Comprehensive Metric Pillars:
    1. Balance
    2. Equity
    3. Unrealized P/L
    4. Realized P/L
    5. Peak-to-Trough Drawdown ($ and %)
    6. Gross / Net Exposure
    7. Sector / Currency Exposure Breakdown
    8. Margin Utilization & Free Margin
    """

    # Default sector classification lookup table
    DEFAULT_SECTOR_MAP: Dict[str, str] = {
        "AAPL": "Technology",
        "MSFT": "Technology",
        "NVDA": "Technology",
        "GOOGL": "Technology",
        "AMZN": "Consumer Cyclical",
        "TSLA": "Consumer Cyclical",
        "JPM": "Financials",
        "BAC": "Financials",
        "EUR/USD": "Forex",
        "GBP/USD": "Forex",
        "USD/JPY": "Forex",
        "BTC/USD": "Crypto",
        "ETH/USD": "Crypto",
    }

    # Default currency classification lookup table
    DEFAULT_CURRENCY_MAP: Dict[str, str] = {
        "AAPL": "USD",
        "MSFT": "USD",
        "NVDA": "USD",
        "EUR/USD": "EUR",
        "GBP/USD": "GBP",
        "USD/JPY": "JPY",
        "BTC/USD": "USD",
    }

    def __init__(
        self,
        initial_capital: Decimal = Decimal("100000.00"),
        currency: str = "USD",
        default_leverage: float = 1.0,
    ) -> None:
        if initial_capital <= Decimal("0"):
            raise ValueError("initial_capital must be positive")
        self.initial_capital = initial_capital
        self.cash_balance = initial_capital
        self.currency = currency
        self.default_leverage = default_leverage

        self.positions: Dict[str, Position] = {}
        self.realized_pnl = Decimal("0.00")
        self.peak_equity = initial_capital
        self.max_drawdown_pct = 0.0

        self.equity_history: Dict[datetime, Decimal] = {}
        self.snapshot_history: List[PortfolioSnapshot] = []

        self.sector_map: Dict[str, str] = {**self.DEFAULT_SECTOR_MAP}
        self.currency_map: Dict[str, str] = {**self.DEFAULT_CURRENCY_MAP}
        self.leverage_map: Dict[str, float] = {}

    def register_sector_mapping(self, symbol: str, sector: str) -> None:
        """Register custom sector classification for a ticker symbol."""
        self.sector_map[symbol.upper()] = sector

    def register_currency_mapping(self, symbol: str, currency: str) -> None:
        """Register custom quote currency mapping for a ticker symbol."""
        self.currency_map[symbol.upper()] = currency.upper()

    def set_position_leverage(self, symbol: str, leverage: float) -> None:
        """Set position leverage allowance."""
        self.leverage_map[symbol.upper()] = leverage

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
        Update position balance, average entry price, and realized PnL following a trade fill.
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

            # Realize PnL on closed quantity portion
            closed_pnl = (fill_price - current_pos.average_entry_price) * quantity_delta
            self.realized_pnl += closed_pnl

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
        """Update current mark-to-market prices for all active positions."""
        for sym, price in current_prices.items():
            s_upper = sym.upper()
            if s_upper in self.positions:
                self.positions[s_upper].update_price(price)

    def calculate_total_equity(self) -> Decimal:
        """Calculate total portfolio equity (Cash Balance + Market Value of open holdings)."""
        positions_value = sum(
            (pos.quantity * pos.current_price) for pos in self.positions.values()
        )
        return self.cash_balance + positions_value

    def calculate_unrealized_pnl(self) -> Decimal:
        """Calculate total unrealized PnL across open positions."""
        return sum(
            (pos.current_price - pos.average_entry_price) * pos.quantity
            for pos in self.positions.values()
        )

    def get_drawdown(self) -> Tuple[Decimal, float]:
        """
        Calculate current peak-to-trough drawdown dollar amount and percentage.
        """
        equity = self.calculate_total_equity()
        if equity > self.peak_equity:
            self.peak_equity = equity

        drawdown_amount = max(Decimal("0.00"), self.peak_equity - equity)
        drawdown_pct = float((drawdown_amount / self.peak_equity) * Decimal("100")) if self.peak_equity > Decimal("0") else 0.0

        if drawdown_pct > self.max_drawdown_pct:
            self.max_drawdown_pct = drawdown_pct

        return drawdown_amount, round(drawdown_pct, 2)

    def get_exposures(self) -> Dict[str, float]:
        """
        Calculate Long, Short, Gross, and Net notional exposures and equity percentages.
        """
        equity = float(self.calculate_total_equity())
        long_exp = 0.0
        short_exp = 0.0

        for pos in self.positions.values():
            notional = float(pos.quantity * pos.current_price)
            if pos.quantity > Decimal("0"):
                long_exp += notional
            else:
                short_exp += abs(notional)

        gross_exp = long_exp + short_exp
        net_exp = long_exp - short_exp

        gross_pct = (gross_exp / equity * 100.0) if equity > 0 else 0.0
        net_pct = (net_exp / equity * 100.0) if equity > 0 else 0.0

        return {
            "long_exposure": round(long_exp, 2),
            "short_exposure": round(short_exp, 2),
            "gross_exposure": round(gross_exp, 2),
            "net_exposure": round(net_exp, 2),
            "gross_exposure_pct": round(gross_pct, 2),
            "net_exposure_pct": round(net_pct, 2),
        }

    def get_sector_exposure(self) -> Dict[str, float]:
        """
        Calculate gross exposure percentage breakdown by sector.
        """
        sector_notionals: Dict[str, float] = {}
        total_gross = 0.0

        for sym, pos in self.positions.items():
            notional = float(abs(pos.quantity * pos.current_price))
            sector = self.sector_map.get(sym, "Unclassified")
            sector_notionals[sector] = sector_notionals.get(sector, 0.0) + notional
            total_gross += notional

        if total_gross <= 0:
            return {}

        return {
            sector: round((notional / total_gross) * 100.0, 2)
            for sector, notional in sector_notionals.items()
        }

    def get_currency_exposure(self) -> Dict[str, float]:
        """
        Calculate gross exposure percentage breakdown by currency.
        """
        curr_notionals: Dict[str, float] = {}
        total_gross = 0.0

        for sym, pos in self.positions.items():
            notional = float(abs(pos.quantity * pos.current_price))
            curr = self.currency_map.get(sym, "USD")
            curr_notionals[curr] = curr_notionals.get(curr, 0.0) + notional
            total_gross += notional

        if total_gross <= 0:
            return {}

        return {
            curr: round((notional / total_gross) * 100.0, 2)
            for curr, notional in curr_notionals.items()
        }

    def get_margin_utilization(self) -> Tuple[float, float, float]:
        """
        Calculate Used Margin, Free Margin, and Margin Utilization Percentage.
        """
        equity = float(self.calculate_total_equity())
        used_margin = 0.0

        for sym, pos in self.positions.items():
            notional = float(abs(pos.quantity * pos.current_price))
            lev = self.leverage_map.get(sym, self.default_leverage)
            used_margin += notional / lev

        free_margin = max(0.0, equity - used_margin)
        utilization_pct = (used_margin / equity * 100.0) if equity > 0 else 0.0

        return round(used_margin, 2), round(free_margin, 2), round(utilization_pct, 2)

    def record_equity(self, timestamp: datetime) -> Decimal:
        """Record current equity and generate complete portfolio snapshot at timestamp."""
        equity = self.calculate_total_equity()
        self.equity_history[timestamp] = equity

        snapshot = self.get_portfolio_snapshot(timestamp)
        self.snapshot_history.append(snapshot)
        return equity

    def get_portfolio_snapshot(self, timestamp: Optional[datetime] = None) -> PortfolioSnapshot:
        """
        Generate complete 8-pillar portfolio simulation snapshot.
        """
        ts = timestamp or datetime.now(timezone.utc)
        eq = float(self.calculate_total_equity())
        unrealized = float(self.calculate_unrealized_pnl())
        dd_amt, dd_pct = self.get_drawdown()
        exposures = self.get_exposures()
        used_m, free_m, m_util_pct = self.get_margin_utilization()

        return PortfolioSnapshot(
            timestamp=ts,
            balance=float(self.cash_balance + self.realized_pnl),
            equity=eq,
            unrealized_pnl=unrealized,
            realized_pnl=float(self.realized_pnl),
            peak_equity=float(self.peak_equity),
            drawdown_amount=float(dd_amt),
            drawdown_pct=dd_pct,
            max_drawdown_pct=round(self.max_drawdown_pct, 2),
            long_exposure=exposures["long_exposure"],
            short_exposure=exposures["short_exposure"],
            gross_exposure=exposures["gross_exposure"],
            net_exposure=exposures["net_exposure"],
            gross_exposure_pct=exposures["gross_exposure_pct"],
            net_exposure_pct=exposures["net_exposure_pct"],
            used_margin=used_m,
            free_margin=free_m,
            margin_utilization_pct=m_util_pct,
            sector_exposure=self.get_sector_exposure(),
            currency_exposure=self.get_currency_exposure(),
        )

    def get_equity_series(self) -> pd.Series:
        """Get equity history as a pandas Series."""
        if not self.equity_history:
            return pd.Series(dtype=float)
        series = pd.Series({k: float(v) for k, v in self.equity_history.items()})
        return series.sort_index()


__all__ = [
    "PortfolioSnapshot",
    "BacktestPortfolio",
]
