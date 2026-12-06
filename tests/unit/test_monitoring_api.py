"""
AlphaQuant AI - Unit Tests for Milestone 4 Monitoring & Observability
"""

import pytest
from fastapi.testclient import TestClient

from alphaquant.presentation.api.main import app

client = TestClient(app)


def test_prometheus_metrics_endpoint():
    res = client.get("/api/v1/monitoring/prometheus")
    assert res.status_code == 200
    assert "text/plain" in res.headers["content-type"]
    content = res.text
    assert "alphaquant_cpu_utilization_pct" in content
    assert "alphaquant_fill_rate_pct" in content
    assert "alphaquant_daily_pnl_dollars" in content


def test_monitoring_json_metrics_endpoint():
    res = client.get("/api/v1/monitoring/metrics")
    assert res.status_code == 200
    data = res.json()
    assert "health" in data
    assert "latencies_ms" in data
    assert "execution" in data
    assert "portfolio" in data


def test_health_report_endpoint():
    res = client.get("/api/v1/monitoring/health")
    assert res.status_code == 200
    data = res.json()
    assert "cpu_utilization_pct" in data
    assert "broker_connectivity" in data


def test_latency_stats_endpoint():
    res = client.get("/api/v1/monitoring/latency")
    assert res.status_code == 200
    data = res.json()
    assert "order_routing" in data
    assert "p95_ms" in data["order_routing"]


def test_execution_quality_endpoint():
    res = client.get("/api/v1/monitoring/execution")
    assert res.status_code == 200
    data = res.json()
    assert "fill_rate_pct" in data
    assert "avg_slippage_bps" in data


def test_drift_analysis_endpoint():
    res = client.get("/api/v1/monitoring/drift")
    assert res.status_code == 200
    data = res.json()
    assert "feature_drift_detected" in data


def test_alert_trigger_and_history():
    # 1. Trigger Alert
    res_trig = client.post(
        "/api/v1/monitoring/alerts",
        json={
            "title": "Margin Limit Warning",
            "message": "Used margin reached 80% threshold",
            "severity": "HIGH",
            "source_component": "RiskEngine",
        },
    )
    assert res_trig.status_code == 201
    trig_data = res_trig.json()
    assert trig_data["success"] is True
    assert trig_data["severity"] == "HIGH"

    # 2. Get Alert History
    res_hist = client.get("/api/v1/monitoring/alerts")
    assert res_hist.status_code == 200
    history = res_hist.json()
    assert len(history) >= 1
    assert history[-1]["title"] == "Margin Limit Warning"
