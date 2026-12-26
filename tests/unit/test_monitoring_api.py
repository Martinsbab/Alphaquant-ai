"""
AlphaQuant AI - Unit Tests for Milestone 4 Monitoring & Observability
"""

import pytest
from fastapi.testclient import TestClient
from alphaquant.presentation.api.auth import create_access_token

from alphaquant.presentation.api.main import app

client = TestClient(app)


def test_prometheus_metrics_endpoint():
    res = client.get("/api/v1/monitoring/prometheus")
    assert res.status_code == 200
    assert "alphaquant_cpu_utilization_pct" in res.text
    assert "alphaquant_daily_pnl_dollars" not in res.text
    assert "alphaquant_fill_rate_pct" not in res.text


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
    assert client.get("/api/v1/monitoring/drift").status_code == 503


def test_manual_alert_requires_auth_and_provider():
    payload = {
        "title": "Risk", "message": "Test", "severity": "HIGH"
    }
    assert client.post("/api/v1/monitoring/alerts", json=payload).status_code == 401
    reader = create_access_token({"sub": "tester", "scopes": ["read"]})
    assert client.post("/api/v1/monitoring/alerts", json=payload, headers={"Authorization": f"Bearer {reader}"}).status_code == 403
    admin = create_access_token({"sub": "tester", "scopes": ["admin"]})
    response = client.post("/api/v1/monitoring/alerts", json=payload, headers={"Authorization": f"Bearer {admin}"})
    assert response.status_code == 503
    assert client.get("/api/v1/monitoring/alerts").json() == []
