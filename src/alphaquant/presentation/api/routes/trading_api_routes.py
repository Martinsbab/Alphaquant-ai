"""Trading endpoints stay unavailable until authenticated, authoritative services are wired."""

from datetime import datetime, timezone
from fastapi import APIRouter, HTTPException, Security, status
from alphaquant.presentation.api.auth import get_current_user
from alphaquant.presentation.api.schemas.trading_schemas import OrderSubmitRequest

router = APIRouter(tags=["Trading Operations"])


def unavailable() -> None:
    raise HTTPException(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        detail="Authoritative trading data and execution are not integrated.",
    )


@router.post("/orders", dependencies=[Security(get_current_user, scopes=["trade"])])
async def submit_order(request: OrderSubmitRequest) -> None:
    unavailable()


@router.get("/portfolio", dependencies=[Security(get_current_user, scopes=["read"])])
async def get_portfolio() -> None:
    unavailable()


@router.get("/positions", dependencies=[Security(get_current_user, scopes=["read"])])
async def get_positions() -> None:
    unavailable()


@router.get("/metrics", dependencies=[Security(get_current_user, scopes=["read"])])
async def get_metrics() -> None:
    unavailable()


@router.get("/signals", dependencies=[Security(get_current_user, scopes=["read"])])
async def get_signals() -> None:
    unavailable()


@router.get("/health")
async def health_check() -> dict:
    return {
        "status": "DEGRADED",
        "engine_running": False,
        "broker": "UNVERIFIED",
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
