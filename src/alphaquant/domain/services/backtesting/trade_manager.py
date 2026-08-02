"""
AlphaQuant AI - Backtesting Trade Manager

Records trade fills, tracks realized PnL per closed trade, and logs execution analytics.
"""

from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
from typing import Dict, List, Optional
import logging

from alphaquant.domain.entities.trade import Trade
from alphaquant.shared.kernel.types import OrderSide

logger = logging.getLogger(__name__)


class BacktestTradeManager:
    """
    Trade Manager recording executed trade fills and calculating trade PnL statistics.
    """

    def __init__(self) -> None:
        self.trades: List[Trade] = []
        self.open_buy_fills: Dict[str, List[Dict[str, Decimal]]] = {}

    def record_fill(
        self,
        order_id: str,
        symbol: str,
        side: OrderSide,
        quantity: Decimal,
        fill_price: Decimal,
        commission: Decimal = Decimal("0.0"),
        executed_at: Optional[datetime] = None,
        portfolio_id: str = "backtest_portfolio",
    ) -> Trade:
        """
        Record a trade execution fill and calculate realized PnL.

        Args:
            order_id: Associated Order ID.
            symbol: Ticker symbol.
            side: OrderSide (BUY / SELL).
            quantity: Executed quantity.
            fill_price: Execution fill price.
            commission: Commission fee paid.
            executed_at: Execution timestamp.
            portfolio_id: Portfolio identifier.

        Returns:
            Created Trade entity.
        """
        sym = symbol.upper()
        exec_time = executed_at or datetime.now(timezone.utc)

        realized_pnl: Optional[Decimal] = None

        if side == OrderSide.BUY:
            if sym not in self.open_buy_fills:
                self.open_buy_fills[sym] = []
            self.open_buy_fills[sym].append({"quantity": quantity, "price": fill_price})

        elif side == OrderSide.SELL:
            # Matched FIFO against open buy fills to calculate realized PnL
            rem_qty = quantity
            total_cost = Decimal("0")
            total_matched = Decimal("0")

            if sym in self.open_buy_fills and self.open_buy_fills[sym]:
                fills = self.open_buy_fills[sym]
                while rem_qty > Decimal("0") and fills:
                    head = fills[0]
                    matched_qty = min(rem_qty, head["quantity"])
                    total_cost += matched_qty * head["price"]
                    total_matched += matched_qty
                    rem_qty -= matched_qty

                    head["quantity"] -= matched_qty
                    if head["quantity"] <= Decimal("0"):
                        fills.pop(0)

            if total_matched > Decimal("0"):
                proceeds = total_matched * fill_price
                realized_pnl = proceeds - total_cost - commission

        trade = Trade(
            order_id=order_id,
            portfolio_id=portfolio_id,
            symbol=sym,
            side=side,
            quantity=quantity,
            price=fill_price,
            commission=commission,
            realized_pnl=realized_pnl,
            executed_at=exec_time,
        )

        self.trades.append(trade)
        logger.debug(f"Recorded trade fill {trade.id} for {trade.symbol}: {trade.side.value} {trade.quantity} @ {trade.price}")
        return trade

    def get_trade_history(self) -> List[Trade]:
        """Get complete history of executed trades."""
        return self.trades

    def get_closed_trades(self) -> List[Trade]:
        """Get list of trades with realized PnL (closed positions)."""
        return [t for t in self.trades if t.realized_pnl is not None]

    def get_total_realized_pnl(self) -> Decimal:
        """Calculate total cumulated realized PnL."""
        return sum((t.realized_pnl for t in self.trades if t.realized_pnl is not None), Decimal("0.0"))

    def get_total_commission(self) -> Decimal:
        """Calculate total commission fees paid."""
        return sum((t.commission for t in self.trades), Decimal("0.0"))


__all__ = ["BacktestTradeManager"]
