"""
AlphaQuant AI - Engine Operational Control REST Routes

Routes for starting, stopping, and inspecting trading engine lifecycle.
"""

from __future__ import annotations

from datetime import datetime, timezone
from fastapi import APIRouter, HTTPException, status

from alphaquant.presentation.api.schemas.trading_schemas import (
    EngineStartRequest,
    EngineStatusResponse,
)
from alphaquant.presentation.api.services.engine_manager import TradingEngineManager

router = APIRouter(prefix="/engine", tags=["Engine Operations"])
engine_mgr = TradingEngineManager()


@router.post("/start", response_model=EngineStatusResponse, status_code=status.HTTP_200_OK)
async def start_engine(request: EngineStartRequest):
    """
    POST /engine/start - Starts live trading engine service loop.
    """
    success = engine_mgr.start_engine(broker=request.broker, symbols=request.symbols)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Trading engine is already running.",
        )
    return EngineStatusResponse(
        is_running=engine_mgr.is_running,
        broker=engine_mgr.broker_name,
        active_symbols=engine_mgr.active_symbols,
        uptime_seconds=engine_mgr.get_uptime_seconds(),
        timestamp=datetime.now(timezone.utc).isoformat(),
    )


@router.post("/stop", response_model=EngineStatusResponse, status_code=status.HTTP_200_OK)
async def stop_engine():
    """
    POST /engine/stop - Gracefully halts trading engine service loop.
    """
    success = engine_mgr.stop_engine()
    if not success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Trading engine is not running.",
        )
    return EngineStatusResponse(
        is_running=engine_mgr.is_running,
        broker=engine_mgr.broker_name,
        active_symbols=engine_mgr.active_symbols,
        uptime_seconds=0.0,
        timestamp=datetime.now(timezone.utc).isoformat(),
    )


@router.get("/status", response_model=EngineStatusResponse, status_code=status.HTTP_200_OK)
async def get_engine_status():
    """
    GET /engine/status - Fetches current trading engine status.
    """
    return EngineStatusResponse(
        is_running=engine_mgr.is_running,
        broker=engine_mgr.broker_name,
        active_symbols=engine_mgr.active_symbols,
        uptime_seconds=engine_mgr.get_uptime_seconds(),
        timestamp=datetime.now(timezone.utc).isoformat(),
    )
