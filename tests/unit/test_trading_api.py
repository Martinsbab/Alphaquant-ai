"""Trading must fail closed until execution, authentication and risk are integrated."""

import pytest
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect
from datetime import timedelta

from alphaquant.presentation.api.auth import create_access_token
from alphaquant.presentation.api.main import app

client = TestClient(app)
admin = {"Authorization": f"Bearer {create_access_token({'sub': 'tester', 'scopes': ['admin']})}"}
reader = {"Authorization": f"Bearer {create_access_token({'sub': 'tester', 'scopes': ['read']})}"}
trader = {"Authorization": f"Bearer {create_access_token({'sub': 'tester', 'scopes': ['trade']})}"}


def test_engine_routes_do_not_claim_to_start():
    for method, path in (("post", "start"), ("post", "stop"), ("get", "status")):
        assert getattr(client, method)(f"/api/v1/engine/{path}").status_code == 401
        response = getattr(client, method)(f"/api/v1/engine/{path}", headers=admin)
        assert response.status_code == 503
        assert "not integrated" in response.json()["detail"]


def test_order_is_not_fabricated_and_account_data_is_unavailable():
    payload = {
        "symbol": "EURUSD", "side": "BUY", "order_type": "MARKET",
        "quantity": 10000, "strategy_id": "TEST_STRAT",
    }
    assert client.post("/api/v1/orders", json=payload).status_code == 401
    assert client.post("/api/v1/orders", json=payload, headers=reader).status_code == 403
    order = client.post("/api/v1/orders", json=payload, headers=trader)
    assert order.status_code == 503
    assert "order_id" not in order.json()
    for path in ("portfolio", "positions", "metrics", "signals"):
        assert client.get(f"/api/v1/{path}").status_code == 401
        response = client.get(f"/api/v1/{path}", headers=reader)
        assert response.status_code == 503
        assert "detail" in response.json()


@pytest.mark.parametrize("path", ["market", "orders", "positions"])
def test_websocket_stream_is_closed(path):
    with pytest.raises(WebSocketDisconnect) as error:
        with client.websocket_connect(f"/api/v1/ws/{path}") as websocket:
            websocket.receive_json()
    assert error.value.code == 1008


def test_expired_and_tampered_tokens_are_rejected():
    expired = create_access_token(
        {"sub": "tester", "scopes": ["read"]}, timedelta(seconds=-1)
    )
    assert client.get("/api/v1/portfolio", headers={"Authorization": f"Bearer {expired}"}).status_code == 401
    assert client.get("/api/v1/portfolio", headers={"Authorization": f"Bearer {expired}tampered"}).status_code == 401
