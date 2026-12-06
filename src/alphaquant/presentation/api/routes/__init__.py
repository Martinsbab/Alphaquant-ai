"""
AlphaQuant AI - API Routers Aggregator
"""

from fastapi import APIRouter

from alphaquant.presentation.api.routes.engine_routes import router as engine_router
from alphaquant.presentation.api.routes.monitoring_routes import router as monitoring_router
from alphaquant.presentation.api.routes.trading_api_routes import router as trading_router
from alphaquant.presentation.api.routes.websocket_routes import router as websocket_router

v1_router = APIRouter(prefix="/api/v1")
v1_router.include_router(engine_router)
v1_router.include_router(trading_router)
v1_router.include_router(websocket_router)
v1_router.include_router(monitoring_router)

__all__ = [
    "v1_router",
    "engine_router",
    "trading_router",
    "websocket_router",
    "monitoring_router",
]
