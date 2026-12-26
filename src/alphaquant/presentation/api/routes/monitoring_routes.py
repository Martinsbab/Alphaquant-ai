"""
AlphaQuant AI - Presentation Layer Monitoring & Observability REST Routes

Exposes Prometheus metrics, system health, latency stats, execution fill quality,
feature/model drift analysis, and multi-channel alerting history.
"""

from __future__ import annotations

from typing import Any, Dict, List
from fastapi import APIRouter, HTTPException, Response, Security, status
from pydantic import BaseModel, Field
from alphaquant.presentation.api.auth import get_current_user

from alphaquant.monitoring import (
    AlertManager,
    AlertSeverity,
    DriftMonitor,
    ExecutionMonitor,
    HealthMonitor,
    LatencyMonitor,
    MetricsServer,
    ModelMonitor,
)

router = APIRouter(prefix="/monitoring", tags=["Observability & Monitoring"])

# Instantiate monitoring singletons
health_mon = HealthMonitor()
latency_mon = LatencyMonitor()
exec_mon = ExecutionMonitor()
model_mon = ModelMonitor()
drift_mon = DriftMonitor()
alert_mgr = AlertManager()
metrics_server = MetricsServer(
    health_mon=health_mon,
    latency_mon=latency_mon,
    exec_mon=exec_mon,
    model_mon=model_mon,
)


class TriggerAlertRequest(BaseModel):
    title: str = Field(..., description="Alert title")
    message: str = Field(..., description="Alert message details")
    severity: str = Field("WARNING", description="Severity ('INFO', 'WARNING', 'HIGH', 'CRITICAL')")
    source_component: str = Field("SystemDesk", description="Originating component")


@router.get("/prometheus", response_class=Response, status_code=status.HTTP_200_OK)
async def get_prometheus_metrics():
    """
    GET /monitoring/prometheus - Prometheus text-based exposition metrics format.
    Scraped directly by Prometheus server & Grafana dashboards.
    """
    prom_text = metrics_server.export_prometheus_metrics()
    return Response(content=prom_text, media_type="text/plain; version=0.0.4; charset=utf-8")


@router.get("/metrics", status_code=status.HTTP_200_OK)
async def get_json_metrics():
    """
    GET /monitoring/metrics - Structured JSON metrics snapshot.
    """
    return metrics_server.export_json_metrics()


@router.get("/health", status_code=status.HTTP_200_OK)
async def get_system_health():
    """
    GET /monitoring/health - CPU, Memory, Threads, Disk, and Broker Health Report.
    """
    report = health_mon.get_health_report()
    is_healthy = getattr(report, "is_healthy", True)
    return {
        "status": "HEALTHY" if is_healthy else "DEGRADED",
        "cpu_utilization_pct": getattr(report, "cpu_utilization_pct", 0.0),
        "memory_utilization_pct": getattr(report, "memory_utilization_pct", 0.0),
        "disk_utilization_pct": getattr(report, "disk_utilization_pct", 0.0),
        "thread_count": getattr(report, "active_threads_count", 1),
        "broker_connectivity": "UNVERIFIED",
        "component_health": getattr(report, "component_statuses", {}),
        "timestamp": str(getattr(report, "timestamp", "")),
    }


@router.get("/latency", status_code=status.HTTP_200_OK)
async def get_latency_stats():
    """
    GET /monitoring/latency - Order routing, tick-to-trade, and websocket feed latency (p50, p95, p99).
    """
    return {
        "order_routing": latency_mon.get_stats("order_routing").__dict__,
        "websocket_feed": latency_mon.get_stats("websocket_feed").__dict__,
        "tick_to_trade": latency_mon.get_stats("tick_to_trade").__dict__,
    }


@router.get("/execution", status_code=status.HTTP_200_OK)
async def get_execution_quality():
    """
    GET /monitoring/execution - Fill quality, slippage, and order rejection analytics.
    """
    summary = exec_mon.get_summary()
    return summary.__dict__


@router.get("/drift", status_code=status.HTTP_200_OK)
async def get_drift_analysis():
    """
    GET /monitoring/drift - Kolmogorov-Smirnov feature drift and model accuracy decay report.
    """
    raise HTTPException(status_code=503, detail="Drift analysis has no validated live data source.")


@router.get("/alerts", status_code=status.HTTP_200_OK)
async def get_alert_history():
    """
    GET /monitoring/alerts - Recent alert history and active notifications.
    """
    return [
        {
            "alert_id": a.alert_id,
            "title": a.title,
            "message": a.message,
            "severity": a.severity.value,
            "source_component": a.source_component,
            "timestamp": a.timestamp,
        }
        for a in alert_mgr.alert_history
    ]


@router.post("/alerts", status_code=status.HTTP_201_CREATED, dependencies=[Security(get_current_user, scopes=["admin"])])
async def trigger_manual_alert(request: TriggerAlertRequest):
    """
    POST /monitoring/alerts - Triggers manual alert across notification channels.
    """
    raise HTTPException(status_code=503, detail="Manual alerting requires authorization and a verified provider.")
