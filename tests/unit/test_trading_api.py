"""
AlphaQuant AI - Unit Tests for Milestone 3 Trading API (PaaS)
"""

import pytest
from fastapi.testclient import TestClient

from alphaquant.presentation.api.main import app

client = TestClient(app)


def test_health_check_endpoint():
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ONLINE"


def test_engine_start_stop_flow():
    # 1. Start Engine
    res_start = client.post(
        "/api/v1/engine/start",
        json={"broker": "paper", "symbols": ["EURUSD", "BTCUSD"]},
    )
    assert res_start.status_code == 200
    data_start = res_start.json()
    assert data_start["is_running"] is True
    assert data_start["broker"] == "paper"

    # 2. Duplicate Start should return 400
    res_dup = client.post("/api/v1/engine/start", json={"broker": "paper"})
    assert res_dup.status_code == 400

    # 3. Get Status
    res_status = client.get("/api/v1/engine/status")
    assert res_status.status_code == 200
    assert res_status.json()["is_running"] is True

    # 4. Stop Engine
    res_stop = client.post("/api/v1/engine/stop")
    assert res_stop.status_code == 200
    assert res_stop.json()["is_running"] is False


def test_trading_rest_endpoints():
    # 1. Submit Order
    res_order = client.post(
        "/api/v1/orders",
        json={
            "symbol": "EURUSD",
            "side": "BUY",
            "order_type": "MARKET",
            "quantity": 10000.0,
            "strategy_id": "TEST_STRAT",
        },
    )
    assert res_order.status_code == 201
    ord_data = res_order.json()
    assert ord_data["success"] is True
    assert ord_data["symbol"] == "EURUSD"

    # 2. Get Portfolio
    res_port = client.get("/api/v1/portfolio")
    assert res_port.status_code == 200
    assert res_port.json()["total_equity"] == 105250.0

    # 3. Get Positions
    res_pos = client.get("/api/v1/positions")
    assert res_pos.status_code == 200
    assert len(res_pos.json()) >= 1

    # 4. Get Metrics
    res_met = client.get("/api/v1/metrics")
    assert res_met.status_code == 200
    assert res_met.json()["sharpe_ratio"] == 2.15

    # 5. Get Signals
    res_sig = client.get("/api/v1/signals")
    assert res_sig.status_code == 200
    assert len(res_sig.json()) >= 1


def test_websocket_market_stream():
    with client.websocket_connect("/api/v1/ws/market") as websocket:
        data = websocket.receive_json()
        assert data["event"] == "MARKET_TICK"
        assert data["symbol"] == "EURUSD"
        assert "bid" in data
        assert "ask" in data
