"""
AlphaQuant AI - Backtesting Broker Rules & Margin Engine Module

Simulates realistic broker account margin management:
- Balance & Equity tracking
- Used Margin & Free Margin calculation
- Margin Level percentage
- Margin Call alerts & warnings
- Stop-Out level automatic liquidation
- Maximum Leverage enforcement (e.g. 1:1 to 1:500)
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple


@dataclass
class BrokerPosition:
    """Represents an open leveraged position tracked by the broker."""

    position_id: str
    symbol: str
    side: str  # "BUY" or "SELL"
    quantity: float
    entry_price: float
    leverage: float
    required_margin: float
    unrealized_pnl: float = 0.0


@dataclass(frozen=True, slots=True)
class MarginAccountState:
    """Snapshot of broker margin account status."""

    balance: float
    equity: float
    used_margin: float
    free_margin: float
    margin_level_pct: float
    max_leverage: float
    margin_call_threshold_pct: float
    stop_out_threshold_pct: float
    is_margin_call: bool
    is_stop_out: bool


class BrokerSimulator:
    """
    Broker & Margin Management Engine.

    Enforces margin rules:
    Balance → $10,000 → Open Position → Margin Used → Free Margin → Margin Call / Stop Out
    """

    def __init__(
        self,
        initial_balance: float = 10000.0,
        max_leverage: float = 30.0,
        margin_call_threshold_pct: float = 100.0,
        stop_out_threshold_pct: float = 50.0,
    ) -> None:
        self.balance = initial_balance
        self.max_leverage = max_leverage
        self.margin_call_threshold_pct = margin_call_threshold_pct
        self.stop_out_threshold_pct = stop_out_threshold_pct

        self._positions: Dict[str, BrokerPosition] = {}
        self._execution_log: List[str] = []

    @property
    def used_margin(self) -> float:
        """Total margin used across all open positions."""
        return sum(pos.required_margin for pos in self._positions.values())

    @property
    def total_unrealized_pnl(self) -> float:
        """Total unrealized PnL across open positions."""
        return sum(pos.unrealized_pnl for pos in self._positions.values())

    @property
    def equity(self) -> float:
        """Account Equity = Balance + Total Unrealized PnL."""
        return self.balance + self.total_unrealized_pnl

    @property
    def free_margin(self) -> float:
        """Free Margin = Equity - Used Margin."""
        return self.equity - self.used_margin

    @property
    def margin_level_pct(self) -> float:
        """Margin Level (%) = (Equity / Used Margin) * 100."""
        if self.used_margin <= 0:
            return 9999.0  # Infinite / safe margin level
        return (self.equity / self.used_margin) * 100.0

    def get_account_state(self) -> MarginAccountState:
        """Get current margin account state snapshot."""
        lvl = self.margin_level_pct
        is_mc = self.used_margin > 0 and lvl <= self.margin_call_threshold_pct
        is_so = self.used_margin > 0 and lvl <= self.stop_out_threshold_pct

        return MarginAccountState(
            balance=round(self.balance, 2),
            equity=round(self.equity, 2),
            used_margin=round(self.used_margin, 2),
            free_margin=round(self.free_margin, 2),
            margin_level_pct=round(lvl, 2),
            max_leverage=self.max_leverage,
            margin_call_threshold_pct=self.margin_call_threshold_pct,
            stop_out_threshold_pct=self.stop_out_threshold_pct,
            is_margin_call=is_mc,
            is_stop_out=is_so,
        )

    def can_open_position(
        self,
        symbol: str,
        quantity: float,
        price: float,
        leverage: Optional[float] = None,
    ) -> Tuple[bool, str]:
        """Check if account has sufficient free margin to open a position."""
        eff_leverage = leverage if (leverage and leverage <= self.max_leverage) else self.max_leverage
        notional = quantity * price
        req_margin = notional / eff_leverage

        if req_margin > self.free_margin:
            return False, f"Insufficient free margin. Required: ${req_margin:.2f}, Free: ${self.free_margin:.2f}"

        return True, "Approved"

    def open_position(
        self,
        position_id: str,
        symbol: str,
        side: str,
        quantity: float,
        price: float,
        leverage: Optional[float] = None,
    ) -> Tuple[bool, str]:
        """
        Open a new leveraged position if margin requirements are met.
        """
        can_open, reason = self.can_open_position(symbol, quantity, price, leverage)
        if not can_open:
            self._execution_log.append(f"REJECTED: {symbol} - {reason}")
            return False, reason

        eff_leverage = leverage if (leverage and leverage <= self.max_leverage) else self.max_leverage
        req_margin = (quantity * price) / eff_leverage

        pos = BrokerPosition(
            position_id=position_id,
            symbol=symbol,
            side=side.upper(),
            quantity=quantity,
            entry_price=price,
            leverage=eff_leverage,
            required_margin=req_margin,
        )
        self._positions[position_id] = pos
        self._execution_log.append(f"OPENED: {position_id} {side} {quantity} {symbol} @ {price} (Margin: ${req_margin:.2f})")
        return True, "Opened"

    def update_market_prices(self, current_prices: Dict[str, float]) -> MarginAccountState:
        """
        Update market prices for all open positions, recalculate unrealized PnL,
        and evaluate Margin Call & Stop-Out triggers.
        """
        for pos in list(self._positions.values()):
            if pos.symbol in current_prices:
                mkt_price = current_prices[pos.symbol]
                if pos.side == "BUY":
                    pos.unrealized_pnl = (mkt_price - pos.entry_price) * pos.quantity
                else:
                    pos.unrealized_pnl = (pos.entry_price - mkt_price) * pos.quantity

        state = self.get_account_state()

        # Stop-Out Liquidations
        if state.is_stop_out:
            self._trigger_stop_out(current_prices)
            state = self.get_account_state()

        return state

    def _trigger_stop_out(self, current_prices: Dict[str, float]) -> List[str]:
        """
        Automatically liquidate positions with highest margin usage when stop-out level is breached.
        """
        liquidated: List[str] = []

        # Sort open positions by largest required margin
        sorted_pos = sorted(self._positions.values(), key=lambda p: p.required_margin, reverse=True)

        for pos in sorted_pos:
            if self.margin_level_pct > self.stop_out_threshold_pct:
                break

            exit_price = current_prices.get(pos.symbol, pos.entry_price)
            self.close_position(pos.position_id, exit_price)
            liquidated.append(pos.position_id)
            self._execution_log.append(f"STOP-OUT LIQUIDATED: {pos.position_id} {pos.symbol} @ {exit_price}")

        return liquidated

    def close_position(self, position_id: str, exit_price: float) -> Tuple[bool, float]:
        """Close an open position, realize PnL, and release used margin."""
        if position_id not in self._positions:
            return False, 0.0

        pos = self._positions.pop(position_id)
        if pos.side == "BUY":
            realized_pnl = (exit_price - pos.entry_price) * pos.quantity
        else:
            realized_pnl = (pos.entry_price - exit_price) * pos.quantity

        self.balance += realized_pnl
        self._execution_log.append(f"CLOSED: {position_id} {pos.symbol} @ {exit_price} (Realized PnL: ${realized_pnl:.2f})")
        return True, round(realized_pnl, 2)


__all__ = [
    "BrokerPosition",
    "MarginAccountState",
    "BrokerSimulator",
]
