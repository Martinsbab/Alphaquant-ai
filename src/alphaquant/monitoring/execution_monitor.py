"""
AlphaQuant AI - Execution Monitor Module

Tracks venue execution metrics: Fill Rate %, Slippage (bps), Order Rejections, Partial Fills, and Broker API Failure rates.
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from datetime import datetime, timezone
import numpy as np
from typing import Dict, List, Optional


@dataclass
class ExecutionMetricsSummary:
    """Execution quality summary metrics."""

    total_submitted_orders: int
    filled_orders_count: int
    partially_filled_orders_count: int
    rejected_orders_count: int
    fill_rate_pct: float
    avg_slippage_bps: float
    max_slippage_bps: float
    broker_api_failures_count: int
    api_error_rate_pct: float


class ExecutionMonitor:
    """
    Real-time Execution & Slippage Monitor.
    """

    def __init__(self, capacity: int = 5000) -> None:
        self.total_orders = 0
        self.filled_orders = 0
        self.partial_fills = 0
        self.rejected_orders = 0
        self.api_failures = 0
        self.slippages_bps: deque[float] = deque(maxlen=capacity)

    def record_order_submitted(self) -> None:
        """Record new submitted order."""
        self.total_orders += 1

    def record_order_filled(self, slippage_bps: float, is_partial: bool = False) -> None:
        """Record order fill event and slippage in bps."""
        if is_partial:
            self.partial_fills += 1
        else:
            self.filled_orders += 1
        self.slippages_bps.append(slippage_bps)

    def record_order_rejected(self, reason: str = "") -> None:
        """Record order venue rejection event."""
        self.rejected_orders += 1

    def record_api_failure(self, endpoint: str = "") -> None:
        """Record broker API network/HTTP failure event."""
        self.api_failures += 1

    def get_summary(self) -> ExecutionMetricsSummary:
        """Compute execution metrics summary."""
        tot = self.total_orders
        fill_pct = (self.filled_orders / tot * 100.0) if tot > 0 else 0.0
        api_err_pct = (self.api_failures / (tot + self.api_failures) * 100.0) if (tot + self.api_failures) > 0 else 0.0

        slips = list(self.slippages_bps)
        avg_slip = float(np.mean(slips)) if slips else 0.0
        max_slip = float(np.max(slips)) if slips else 0.0

        return ExecutionMetricsSummary(
            total_submitted_orders=tot,
            filled_orders_count=self.filled_orders,
            partially_filled_orders_count=self.partial_fills,
            rejected_orders_count=self.rejected_orders,
            fill_rate_pct=round(fill_pct, 2),
            avg_slippage_bps=round(avg_slip, 2),
            max_slippage_bps=round(max_slip, 2),
            broker_api_failures_count=self.api_failures,
            api_error_rate_pct=round(api_err_pct, 2),
        )


__all__ = ["ExecutionMetricsSummary", "ExecutionMonitor"]
