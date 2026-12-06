"""
AlphaQuant AI - Real-Time WebSocket Streaming Routes

Exposes WebSockets for real-time market quote streams, order status updates, and position mark-to-market events.
"""

from __future__ import annotations

import asyncio
from datetime import datetime, timezone
import random
import logging

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from alphaquant.presentation.api.services.engine_manager import TradingEngineManager

router = APIRouter(prefix="/ws", tags=["Real-Time WebSockets"])
engine_mgr = TradingEngineManager()


@router.websocket("/market")
async def websocket_market_endpoint(websocket: WebSocket):
    """
    WebSocket /ws/market - Real-time market tick and order book streaming.
    """
    await engine_mgr.ws_manager.connect_market(websocket)
    try:
        base_price = 1.0850
        while True:
            # Simulate real-time level-1 tick price stream
            base_price += random.choice([-0.0001, 0.0001, 0.0002, -0.0002])
            tick_event = {
                "event": "MARKET_TICK",
                "symbol": "EURUSD",
                "bid": round(base_price, 5),
                "ask": round(base_price + 0.00012, 5),
                "spread": 0.00012,
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }
            await websocket.send_json(tick_event)
            await asyncio.sleep(1.0)
    except WebSocketDisconnect:
        engine_mgr.ws_manager.disconnect_market(websocket)
    except Exception as err:
        logging.getLogger(__name__).error(f"WebSocket market stream error: {err}")
        engine_mgr.ws_manager.disconnect_market(websocket)


@router.websocket("/orders")
async def websocket_orders_endpoint(websocket: WebSocket):
    """
    WebSocket /ws/orders - Real-time order execution fill notifications.
    """
    await engine_mgr.ws_manager.connect_orders(websocket)
    try:
        while True:
            # Keep-alive heartbeat / wait for order broadcasts
            await asyncio.sleep(10.0)
            await websocket.send_json(
                {
                    "event": "HEARTBEAT",
                    "status": "LISTENING",
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                }
            )
    except WebSocketDisconnect:
        engine_mgr.ws_manager.disconnect_orders(websocket)
    except Exception:
        engine_mgr.ws_manager.disconnect_orders(websocket)


@router.websocket("/positions")
async def websocket_positions_endpoint(websocket: WebSocket):
    """
    WebSocket /ws/positions - Real-time position mark-to-market PnL updates.
    """
    await engine_mgr.ws_manager.connect_positions(websocket)
    try:
        while True:
            pos_data = engine_mgr.get_positions()
            await websocket.send_json(
                {
                    "event": "POSITION_SNAPSHOT",
                    "positions": pos_data,
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                }
            )
            await asyncio.sleep(2.0)
    except WebSocketDisconnect:
        engine_mgr.ws_manager.disconnect_positions(websocket)
    except Exception:
        engine_mgr.ws_manager.disconnect_positions(websocket)
