"""
AlphaQuant AI - Integration Workflow 5: Platform API, WebSockets & Monitoring (Scenarios 41-55)

Validates REST API routes, WebSocket real-time tick streaming, Prometheus exporter metrics,
health monitoring, latency statistics, and structured JSON logging.
"""

import json
import logging
import pytest
from fastapi.testclient import TestClient

from alphaquant.presentation.api.main import app
from alphaquant.shared.logging import JSONFormatter, setup_logging


@pytest.fixture
def client():
    return TestClient(app)


# Scenario 41: Platform Root Health Check
def test_scenario_41_root_health_check(client):
    res = client.get("/health")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "ONLINE"
    assert "AlphaQuant" in data["service"]


# Scenario 42: Engine Start Operation
def test_scenario_42_engine_start(client):
    res = client.post(
        "/api/v1/engine/start",
        json={"broker": "oanda", "symbols": ["EURUSD", "GBPUSD"]},
    )
    assert res.status_code in (200, 400)
    if res.status_code == 200:
        data = res.json()
        assert data["is_running"] is True
        assert data["broker"] == "oanda"


# Scenario 43: Engine Status Inspection
def test_scenario_43_engine_status(client):
    res = client.get("/api/v1/engine/status")
    assert res.status_code == 200
    data = res.json()
    assert "is_running" in data
    assert "active_symbols" in data


# Scenario 44: Engine Stop Operation
def test_scenario_44_engine_stop(client):
    res = client.post("/api/v1/engine/stop")
    assert res.status_code in (200, 400)
    if res.status_code == 200:
        data = res.json()
        assert data["is_running"] is False


# Scenario 45: REST Order Submission & ID Allocation
def test_scenario_45_submit_order_rest(client):
    res = client.post(
        "/api/v1/orders",
        json={
            "symbol": "EURUSD",
            "side": "BUY",
            "order_type": "MARKET",
            "quantity": 10000.0,
            "strategy_id": "MOMENTUM_ALPHA_V1",
        },
    )
    assert res.status_code == 201
    data = res.json()
    assert data["success"] is True
    assert data["order_id"].startswith("ORD_")
    assert data["status"] == "SUBMITTED"


# Scenario 46: GET Portfolio Equity Snapshot
def test_scenario_46_get_portfolio_rest(client):
    res = client.get("/api/v1/portfolio")
    assert res.status_code == 200
    data = res.json()
    assert "total_equity" in data
    assert "cash_balance" in data
    assert data["total_equity"] >= 100000.0


# Scenario 47: GET Open Positions List
def test_scenario_47_get_positions_rest(client):
    res = client.get("/api/v1/positions")
    assert res.status_code == 200
    data = res.json()
    assert isinstance(data, list)
    assert len(data) >= 1
    assert data[0]["symbol"] == "EURUSD"


# Scenario 48: GET Performance Metrics Analytics
def test_scenario_48_get_metrics_rest(client):
    res = client.get("/api/v1/metrics")
    assert res.status_code == 200
    data = res.json()
    assert "sharpe_ratio" in data
    assert "max_drawdown" in data
    assert data["sharpe_ratio"] > 0


# Scenario 49: GET Generated Signals Stream
def test_scenario_49_get_signals_rest(client):
    res = client.get("/api/v1/signals")
    assert res.status_code == 200
    data = res.json()
    assert isinstance(data, list)
    assert len(data) >= 1
    assert "signal_id" in data[0]


# Scenario 50: WebSocket Market Tick Streaming Connection
def test_scenario_50_ws_market_stream(client):
    with client.websocket_connect("/api/v1/ws/market") as ws:
        frame = ws.receive_json()
        assert frame["event"] == "MARKET_TICK"
        assert frame["symbol"] == "EURUSD"
        assert "bid" in frame
        assert "ask" in frame


# Scenario 51: Prometheus Metrics Exporter Text Endpoint
def test_scenario_51_prometheus_exporter(client):
    res = client.get("/api/v1/monitoring/prometheus")
    assert res.status_code == 200
    assert "text/plain" in res.headers["content-type"]
    text = res.text
    assert "alphaquant_cpu_utilization_pct" in text
    assert "alphaquant_fill_rate_pct" in text
    assert "alphaquant_daily_pnl_dollars" in text


# Scenario 52: System Health Monitor Report
def test_scenario_52_monitoring_health(client):
    res = client.get("/api/v1/monitoring/health")
    assert res.status_code == 200
    data = res.json()
    assert "cpu_utilization_pct" in data
    assert "memory_utilization_pct" in data
    assert "broker_connectivity" in data


# Scenario 53: Order Routing & Tick-to-Trade Latency Statistics
def test_scenario_53_monitoring_latency(client):
    res = client.get("/api/v1/monitoring/latency")
    assert res.status_code == 200
    data = res.json()
    assert "order_routing" in data
    assert "p95_ms" in data["order_routing"]


# Scenario 54: Multi-Channel Alert Trigger & Alert Log
def test_scenario_54_manual_alert_trigger(client):
    res = client.post(
        "/api/v1/monitoring/alerts",
        json={
            "title": "VaR Threshold Breach",
            "message": "95% 1-Day VaR exceeded 2% limit",
            "severity": "HIGH",
            "source_component": "RiskEngine",
        },
    )
    assert res.status_code == 201
    assert res.json()["success"] is True

    # Retrieve history
    res_hist = client.get("/api/v1/monitoring/alerts")
    assert res_hist.status_code == 200
    history = res_hist.json()
    assert any(a["title"] == "VaR Threshold Breach" for a in history)


# Scenario 55: JSON Structured Logging Serialization with Correlation ID
def test_scenario_55_json_structured_logging():
    formatter = JSONFormatter()
    record = logging.LogRecord(
        name="alphaquant.test",
        level=logging.WARNING,
        pathname="test.py",
        lineno=42,
        msg="Integration Test Risk Warning",
        args=(),
        exc_info=None,
    )
    setattr(record, "correlation_id", "CORR_55_99")

    log_str = formatter.format(record)
    log_json = json.loads(log_str)

    assert log_json["level"] == "WARNING"
    assert log_json["message"] == "Integration Test Risk Warning"
    assert log_json["correlation_id"] == "CORR_55_99"
    assert "timestamp" in log_json
