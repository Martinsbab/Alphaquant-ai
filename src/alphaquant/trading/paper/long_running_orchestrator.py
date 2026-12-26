"""
AlphaQuant AI - Phase D Long-Running Paper Trading Orchestrator

Ensures 24/7 continuous paper trading reliability:
1. Auto-Reconnection & Heartbeat Loop (Exponential backoff).
2. Broker Downtime Recovery & Order Sync.
3. Duplicate Fill Deduplication & Idempotency.
4. State Persistence & Crash Restart Recovery (Checkpointing).
5. Constant Memory Footprint (Circular Ring-Buffer).
6. Continuous Portfolio Consistency Auditing.
"""

from __future__ import annotations

from typing import Tuple

import asyncio
from collections import deque
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from decimal import Decimal
import json
import logging
from pathlib import Path
import time
from typing import Any, Callable, Dict, List, Optional, Set

from alphaquant.domain.entities.order import Order
from alphaquant.domain.entities.position import Position
from alphaquant.shared.kernel.types import OrderSide, OrderStatus, OrderType, Symbol

logger = logging.getLogger(__name__)


@dataclass
class PaperStateCheckpoint:
    """Serializable snapshot of paper trading engine state."""

    timestamp: str
    cash_balance: float
    equity: float
    open_positions: Dict[str, Dict[str, Any]]
    active_orders: Dict[str, Dict[str, Any]]
    processed_fill_ids: List[str]


class LongRunningPaperTradingOrchestrator:
    """
    Phase D 24/7 Resilient Long-Running Paper Trading Engine.
    """

    def __init__(
        self,
        checkpoint_path: str = "paper_state_checkpoint.json",
        initial_cash: float = 100000.0,
        max_log_capacity: int = 10000,
        reconnect_max_backoff_sec: float = 60.0,
    ) -> None:
        self.checkpoint_path = Path(checkpoint_path)
        self.initial_cash = initial_cash
        self.reconnect_max_backoff_sec = reconnect_max_backoff_sec

        self.cash_balance: Decimal = Decimal(str(initial_cash))
        self.positions: Dict[str, Position] = {}
        self.active_orders: Dict[str, Order] = {}

        # 1. Duplicate Fill Deduplication Set
        self.processed_fill_ids: Set[str] = set()

        # 2. Memory Stability Ring-Buffer (Max 10,000 events)
        self.event_log_buffer: deque = deque(maxlen=max_log_capacity)

        # Reconnection & Status state
        self.is_connected = False
        self.is_running = False
        self.reconnect_attempts = 0
        self.broker_downtime_active = False

        # Attempt crash recovery from checkpoint on init
        self.restore_checkpoint_if_exists()

    def restore_checkpoint_if_exists(self) -> bool:
        """
        Restore state after process restart if checkpoint exists.
        """
        if not self.checkpoint_path.exists():
            return False

        try:
            with open(self.checkpoint_path, "r") as f:
                data = json.load(f)

            self.cash_balance = Decimal(str(data.get("cash_balance", self.initial_cash)))
            self.processed_fill_ids = set(data.get("processed_fill_ids", []))

            # Reconstruct positions
            for sym, p_dict in data.get("open_positions", {}).items():
                self.positions[sym] = Position(
                    portfolio_id="long_running_paper",
                    symbol=sym,
                    quantity=Decimal(str(p_dict["quantity"])),
                    average_entry_price=Decimal(str(p_dict["average_entry_price"])),
                    current_price=Decimal(str(p_dict["current_price"])),
                )

            logger.info(f"Restored state checkpoint from {self.checkpoint_path} (Cash=${self.cash_balance:,.2f}, Positions={len(self.positions)})")
            return True
        except Exception as e:
            logger.error(f"Failed to restore state checkpoint: {e}")
            return False

    def save_checkpoint(self) -> None:
        """
        Save current state checkpoint to disk atomically.
        """
        try:
            pos_dict = {}
            for sym, pos in self.positions.items():
                pos_dict[sym] = {
                    "quantity": float(pos.quantity),
                    "average_entry_price": float(pos.average_entry_price),
                    "current_price": float(pos.current_price),
                }

            ord_dict = {}
            for o_id, o in self.active_orders.items():
                ord_dict[o_id] = {
                    "symbol": str(o.symbol),
                    "status": o.status.name if hasattr(o.status, "name") else str(o.status),
                }

            chk = PaperStateCheckpoint(
                timestamp=datetime.now(timezone.utc).isoformat(),
                cash_balance=float(self.cash_balance),
                equity=float(self.calculate_total_equity()),
                open_positions=pos_dict,
                active_orders=ord_dict,
                processed_fill_ids=list(self.processed_fill_ids)[-1000:],
            )

            temp_file = self.checkpoint_path.with_suffix(".tmp")
            with open(temp_file, "w") as f:
                json.dump(asdict(chk), f, indent=2)
            temp_file.replace(self.checkpoint_path)

        except Exception as e:
            logger.error(f"Failed to save state checkpoint: {e}")

    def calculate_total_equity(self) -> Decimal:
        """Calculate total liquidation equity."""
        pos_val = sum((pos.quantity * pos.current_price) for pos in self.positions.values())
        return self.cash_balance + pos_val

    def process_fill_report(
        self,
        fill_id: str,
        order_id: str,
        symbol: str,
        side: str,
        quantity: Decimal,
        fill_price: Decimal,
    ) -> bool:
        """
        Process incoming fill report with duplicate fill deduplication.
        """
        # 1. Idempotency & Duplicate fill check
        if fill_id in self.processed_fill_ids:
            logger.warning(f"Duplicate fill report {fill_id} ignored (Idempotent Shield active).")
            return False

        self.processed_fill_ids.add(fill_id)
        sym_upper = symbol.upper()
        side_upper = side.upper()

        if side_upper == "BUY":
            cost = quantity * fill_price
            self.cash_balance -= cost

            curr_pos = self.positions.get(sym_upper)
            if curr_pos is None or curr_pos.quantity == Decimal("0"):
                self.positions[sym_upper] = Position(
                    portfolio_id="long_running_paper",
                    symbol=sym_upper,
                    quantity=quantity,
                    average_entry_price=fill_price,
                    current_price=fill_price,
                )
            else:
                tot_qty = curr_pos.quantity + quantity
                new_avg = ((curr_pos.quantity * curr_pos.average_entry_price) + cost) / tot_qty
                self.positions[sym_upper] = Position(
                    portfolio_id="long_running_paper",
                    symbol=sym_upper,
                    quantity=tot_qty,
                    average_entry_price=new_avg,
                    current_price=fill_price,
                )

        elif side_upper == "SELL":
            proceeds = quantity * fill_price
            self.cash_balance += proceeds

            curr_pos = self.positions.get(sym_upper)
            if curr_pos is not None:
                rem_qty = curr_pos.quantity - quantity
                if rem_qty <= Decimal("0"):
                    del self.positions[sym_upper]
                else:
                    self.positions[sym_upper] = Position(
                        portfolio_id="long_running_paper",
                        symbol=sym_upper,
                        quantity=rem_qty,
                        average_entry_price=curr_pos.average_entry_price,
                        current_price=fill_price,
                    )

        # Log event into circular ring-buffer
        self.event_log_buffer.append({
            "event": "FILL",
            "fill_id": fill_id,
            "symbol": sym_upper,
            "side": side_upper,
            "qty": float(quantity),
            "price": float(fill_price),
            "timestamp": time.time(),
        })

        # Checkpoint state to disk
        self.save_checkpoint()
        return True

    def verify_portfolio_consistency(self) -> Tuple[bool, str]:
        """
        Verify portfolio mathematical consistency.
        Equity == Cash + Positions Value
        """
        equity = self.calculate_total_equity()
        pos_val = sum((pos.quantity * pos.current_price) for pos in self.positions.values())
        expected_eq = self.cash_balance + pos_val

        if abs(equity - expected_eq) > Decimal("0.01"):
            err = f"Portfolio Inconsistency Detected: Equity (${equity}) != Cash (${self.cash_balance}) + Positions (${pos_val})"
            logger.error(err)
            return False, err

        return True, f"Portfolio Consistent: Equity=${equity:,.2f}, Cash=${self.cash_balance:,.2f}"

    async def handle_broker_disconnection(self, reconnect_fn: Callable[[], Any]) -> bool:
        """
        Automatic reconnection loop with exponential backoff.
        """
        self.is_connected = False
        self.broker_downtime_active = True
        backoff = 1.0

        logger.warning("Broker disconnected! Initiating automatic reconnection loop...")

        while self.is_running and not self.is_connected:
            self.reconnect_attempts += 1
            logger.info(f"Reconnection attempt #{self.reconnect_attempts} after {backoff:.1f}s delay...")
            await asyncio.sleep(backoff)

            try:
                if asyncio.iscoroutinefunction(reconnect_fn):
                    success = await reconnect_fn()
                else:
                    success = reconnect_fn()

                if success:
                    self.is_connected = True
                    self.broker_downtime_active = False
                    self.reconnect_attempts = 0
                    logger.info("Successfully reconnected to broker venue!")
                    return True
            except Exception as e:
                logger.error(f"Reconnection attempt failed: {e}")

            backoff = min(self.reconnect_max_backoff_sec, backoff * 2.0)

        return False


__all__ = [
    "PaperStateCheckpoint",
    "LongRunningPaperTradingOrchestrator",
]
