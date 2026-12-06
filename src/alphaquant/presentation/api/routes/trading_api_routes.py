"""
AlphaQuant AI - Trading Operations REST Routes

Exposes endpoints for submitting orders, querying real-time portfolio equity, open positions,
performance analytics, and strategy signal streams.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import List
import uuid

from fastapi import APIRouter, status

from alphaquant.presentation.api.schemas.trading_schemas import (
    OrderResponse,
    OrderSubmitRequest,
    PerformanceMetricsResponse,
    PortfolioResponse,
    PositionResponse,
    SignalResponse,
)
from alphaquant.presentation.api.services.engine_manager import TradingEngineManager

router = APIRouter(tags=["Trading Operations"])
engine_mgr = TradingEngineManager()


@router.post("/orders", response_model=OrderResponse, status_code=status.HTTP_201_CREATED)
async def submit_order(request: OrderSubmitRequest):
    """
    POST /orders - Submits a new market or limit order.
    """
    order_id = f"ORD_{uuid.uuid4().hex[:8].upper()}"
    broker_id = f"BROKER_{order_id}"

    res_dict = {
        "success": True,
        "order_id": order_id,
        "broker_order_id": broker_id,
        "symbol": request.symbol,
        "side": request.side,
        "order_type": request.order_type,
        "quantity": request.quantity,
        "status": "SUBMITTED",
        "message": f"Order {order_id} submitted to {engine_mgr.broker_name}",
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }

    engine_mgr.add_order(res_dict)

    # Broadcast order to WebSocket subscribers
    await engine_mgr.ws_manager.broadcast_order_update(res_dict)

    return OrderResponse(**res_dict)


@router.get("/portfolio", response_model=PortfolioResponse, status_code=status.HTTP_200_OK)
async def get_portfolio():
    """
    GET /portfolio - Returns real-time portfolio equity and margin snapshot.
    """
    return PortfolioResponse(**engine_mgr.get_portfolio())


@router.get("/positions", response_model=List[PositionResponse], status_code=status.HTTP_200_OK)
async def get_positions():
    """
    GET /positions - Returns list of active open positions.
    """
    raw_positions = engine_mgr.get_positions()
    return [PositionResponse(**p) for p in raw_positions]


@router.get("/metrics", response_model=PerformanceMetricsResponse, status_code=status.HTTP_200_OK)
async def get_metrics():
    """
    GET /metrics - Returns live strategy performance analytics.
    """
    return PerformanceMetricsResponse(**engine_mgr.get_metrics())


@router.get("/signals", response_model=List[SignalResponse], status_code=status.HTTP_200_OK)
async def get_signals():
    """
    GET /signals - Returns recent strategy trading signals.
    """
    raw_signals = engine_mgr.get_signals()
    return [SignalResponse(**s) for s in raw_signals]


@router.get("/health", status_code=status.HTTP_200_OK)
async def health_check():
    """
    GET /health - Service health monitoring endpoint.
    """
    return {
        "status": "ONLINE",
        "engine_running": engine_mgr.is_running,
        "broker": engine_mgr.broker_name,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
