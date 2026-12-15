"""Trading must fail closed until execution, authentication and risk are integrated."""

import pytest
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from alphaquant.presentation.api.main import app

client = TestClient(app)


def test_engine_routes_do_not_claim_to_start():
    for method, path in (("post", "start"), ("post", "stop"), ("get", "status")):
        response = getattr(client, method)(f"/api/v1/engine/{path}")
        assert response.status_code == 503
        assert "not integrated" in response.json()["detail"]


def test_order_is_not_fabricated_and_account_data_is_unavailable():
    order = client.post("/api/v1/orders", json={
        "symbol": "EURUSD", "side": "BUY", "order_type": "MARKET",
        "quantity": 10000, "strategy_id": "TEST_STRAT",
    })
    assert order.status_code == 503
    assert "order_id" not in order.json()
    for path in ("portfolio", "positions", "metrics", "signals"):
        response = client.get(f"/api/v1/{path}")
        assert response.status_code == 503
        assert "detail" in response.json()


@pytest.mark.parametrize("path", ["market", "orders", "positions"])
def test_websocket_stream_is_closed(path):
    with pytest.raises(WebSocketDisconnect) as error:
        with client.websocket_connect(f"/api/v1/ws/{path}") as websocket:
            websocket.receive_json()
    assert error.value.code == 1008
