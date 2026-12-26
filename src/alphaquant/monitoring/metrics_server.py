"""
AlphaQuant AI - Metrics Server Module

Exports Prometheus-compatible metrics and REST JSON endpoints for external monitoring dashboards (Grafana).
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
import json
import logging
from typing import Any, Dict, Optional

from alphaquant.monitoring.execution_monitor import ExecutionMonitor
from alphaquant.monitoring.health_monitor import HealthMonitor
from alphaquant.monitoring.latency_monitor import LatencyMonitor
from alphaquant.monitoring.model_monitor import ModelMonitor

logger = logging.getLogger(__name__)


class MetricsServer:
    """
    Prometheus & JSON Metrics Exporter.
    """

    def __init__(
        self,
        health_mon: Optional[HealthMonitor] = None,
        latency_mon: Optional[LatencyMonitor] = None,
        exec_mon: Optional[ExecutionMonitor] = None,
        model_mon: Optional[ModelMonitor] = None,
    ) -> None:
        self.health_mon = health_mon or HealthMonitor()
        self.latency_mon = latency_mon or LatencyMonitor()
        self.exec_mon = exec_mon or ExecutionMonitor()
        self.model_mon = model_mon or ModelMonitor()

        self.daily_realized_pnl: Optional[float] = None
        self.unrealized_pnl: Optional[float] = None
        self.margin_utilization_pct: Optional[float] = None
        self.drawdown_utilization_pct: Optional[float] = None

    def update_portfolio_metrics(
        self,
        daily_realized_pnl: float,
        unrealized_pnl: float,
        margin_utilization_pct: float,
        drawdown_utilization_pct: float,
    ) -> None:
        """Update live portfolio financial and risk utilization metrics."""
        self.daily_realized_pnl = daily_realized_pnl
        self.unrealized_pnl = unrealized_pnl
        self.margin_utilization_pct = margin_utilization_pct
        self.drawdown_utilization_pct = drawdown_utilization_pct

    def export_json_metrics(self) -> Dict[str, Any]:
        """Generate structured JSON metrics payload for REST endpoints."""
        health = self.health_mon.get_health_report()
        lat_order = self.latency_mon.get_stats("order_routing")
        lat_ws = self.latency_mon.get_stats("websocket_feed")
        lat_t2t = self.latency_mon.get_stats("tick_to_trade")
        execution = self.exec_mon.get_summary()
        model = self.model_mon.get_summary()

        return {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "health": asdict(health),
            "latencies_ms": {
                "order_routing": asdict(lat_order),
                "websocket_feed": asdict(lat_ws),
                "tick_to_trade": asdict(lat_t2t),
            },
            "execution": asdict(execution),
            "model_performance": asdict(model),
            "portfolio": {
                "daily_realized_pnl": round(self.daily_realized_pnl, 2) if self.daily_realized_pnl is not None else None,
                "unrealized_pnl": round(self.unrealized_pnl, 2) if self.unrealized_pnl is not None else None,
                "margin_utilization_pct": round(self.margin_utilization_pct, 2) if self.margin_utilization_pct is not None else None,
                "drawdown_utilization_pct": round(self.drawdown_utilization_pct, 2) if self.drawdown_utilization_pct is not None else None,
            },
        }

    def export_prometheus_metrics(self) -> str:
        """Generate Prometheus exposition text format strings."""
        m = self.export_json_metrics()
        h = m["health"]
        e = m["execution"]
        p = m["portfolio"]
        lat = m["latencies_ms"]["order_routing"]

        lines = [
            "# HELP alphaquant_cpu_utilization_pct System CPU usage percent",
            "# TYPE alphaquant_cpu_utilization_pct gauge",
            f"alphaquant_cpu_utilization_pct {h['cpu_utilization_pct']}",
            "# HELP alphaquant_memory_utilization_pct System Memory usage percent",
            "# TYPE alphaquant_memory_utilization_pct gauge",
            f"alphaquant_memory_utilization_pct {h['memory_utilization_pct']}",
        ]
        if lat["count"]:
            lines += ["# TYPE alphaquant_order_routing_latency_p95_ms gauge",
                      f"alphaquant_order_routing_latency_p95_ms {lat['p95_ms']}"]
        if e["total_submitted_orders"]:
            lines += ["# TYPE alphaquant_fill_rate_pct gauge",
                      f"alphaquant_fill_rate_pct {e['fill_rate_pct']}"]
        if p["daily_realized_pnl"] is not None:
            lines += ["# TYPE alphaquant_daily_pnl_dollars gauge",
                      f"alphaquant_daily_pnl_dollars {p['daily_realized_pnl']}"]
        return "\n".join(lines) + "\n"


__all__ = ["MetricsServer"]
