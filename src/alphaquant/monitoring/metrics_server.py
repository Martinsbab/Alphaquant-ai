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

        self.daily_realized_pnl: float = 0.0
        self.unrealized_pnl: float = 0.0
        self.margin_utilization_pct: float = 0.0
        self.drawdown_utilization_pct: float = 0.0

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
                "daily_realized_pnl": round(self.daily_realized_pnl, 2),
                "unrealized_pnl": round(self.unrealized_pnl, 2),
                "margin_utilization_pct": round(self.margin_utilization_pct, 2),
                "drawdown_utilization_pct": round(self.drawdown_utilization_pct, 2),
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
            f"# HELP alphaquant_cpu_utilization_pct System CPU usage percent",
            f"# TYPE alphaquant_cpu_utilization_pct gauge",
            f"alphaquant_cpu_utilization_pct {h['cpu_utilization_pct']}",
            f"# HELP alphaquant_memory_utilization_pct System Memory usage percent",
            f"# TYPE alphaquant_memory_utilization_pct gauge",
            f"alphaquant_memory_utilization_pct {h['memory_utilization_pct']}",
            f"# HELP alphaquant_order_routing_latency_p95_ms Order routing latency P95 in ms",
            f"# TYPE alphaquant_order_routing_latency_p95_ms gauge",
            f"alphaquant_order_routing_latency_p95_ms {lat['p95_ms']}",
            f"# HELP alphaquant_fill_rate_pct Execution fill rate percentage",
            f"# TYPE alphaquant_fill_rate_pct gauge",
            f"alphaquant_fill_rate_pct {e['fill_rate_pct']}",
            f"# HELP alphaquant_avg_slippage_bps Average execution slippage in bps",
            f"# TYPE alphaquant_avg_slippage_bps gauge",
            f"alphaquant_avg_slippage_bps {e['avg_slippage_bps']}",
            f"# HELP alphaquant_daily_pnl_dollars Daily realized PnL in USD",
            f"# TYPE alphaquant_daily_pnl_dollars gauge",
            f"alphaquant_daily_pnl_dollars {p['daily_realized_pnl']}",
            f"# HELP alphaquant_margin_utilization_pct Risk margin utilization percent",
            f"# TYPE alphaquant_margin_utilization_pct gauge",
            f"alphaquant_margin_utilization_pct {p['margin_utilization_pct']}",
        ]
        return "\n".join(lines) + "\n"


__all__ = ["MetricsServer"]
