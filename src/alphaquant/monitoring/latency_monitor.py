"""
AlphaQuant AI - Latency Monitor Module

Tracks system latencies: Order Routing Latency, Websocket Feed Latency, and Tick-to-Trade Latency with P50/P95/P99 percentiles.
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from datetime import datetime, timezone
import numpy as np
from typing import Dict, List, Optional


@dataclass
class LatencyStats:
    """Latency percentile metrics summary."""

    metric_name: str
    count: int
    mean_ms: float
    min_ms: float
    max_ms: float
    p50_ms: float
    p95_ms: float
    p99_ms: float


class LatencyMonitor:
    """
    Real-time Latency Tracker for Order Routing, Market Data Feeds, and Strategy Signal Processing.
    """

    def __init__(self, capacity: int = 5000) -> None:
        self.order_routing_latencies_ms: deque[float] = deque(maxlen=capacity)
        self.websocket_feed_latencies_ms: deque[float] = deque(maxlen=capacity)
        self.tick_to_trade_latencies_ms: deque[float] = deque(maxlen=capacity)

    def record_order_routing_latency(self, latency_ms: float) -> None:
        """Record order submission -> venue acknowledgment round-trip latency in ms."""
        self.order_routing_latencies_ms.append(max(0.0, latency_ms))

    def record_websocket_feed_latency(self, latency_ms: float) -> None:
        """Record market data feed tick latency in ms."""
        self.websocket_feed_latencies_ms.append(max(0.0, latency_ms))

    def record_tick_to_trade_latency(self, latency_ms: float) -> None:
        """Record tick arrival -> signal -> order generation processing latency in ms."""
        self.tick_to_trade_latencies_ms.append(max(0.0, latency_ms))

    def get_stats(self, metric_name: str = "order_routing") -> LatencyStats:
        """Calculate P50, P95, P99 percentile statistics for requested latency metric."""
        if metric_name == "order_routing":
            buf = list(self.order_routing_latencies_ms)
        elif metric_name == "websocket_feed":
            buf = list(self.websocket_feed_latencies_ms)
        elif metric_name == "tick_to_trade":
            buf = list(self.tick_to_trade_latencies_ms)
        else:
            raise ValueError(f"Unknown latency metric name '{metric_name}'")

        if not buf:
            return LatencyStats(metric_name, 0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0)

        arr = np.array(buf)
        return LatencyStats(
            metric_name=metric_name,
            count=len(arr),
            mean_ms=round(float(np.mean(arr)), 2),
            min_ms=round(float(np.min(arr)), 2),
            max_ms=round(float(np.max(arr)), 2),
            p50_ms=round(float(np.percentile(arr, 50)), 2),
            p95_ms=round(float(np.percentile(arr, 95)), 2),
            p99_ms=round(float(np.percentile(arr, 99)), 2),
        )


__all__ = ["LatencyStats", "LatencyMonitor"]
