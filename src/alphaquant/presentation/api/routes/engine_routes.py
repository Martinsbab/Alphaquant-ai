"""
AlphaQuant AI - Engine Operational Control REST Routes

Routes for starting, stopping, and inspecting trading engine lifecycle.
"""

from fastapi import APIRouter, HTTPException, Security, status

from alphaquant.presentation.api.auth import get_current_user

router = APIRouter(prefix="/engine", tags=["Engine Operations"], dependencies=[Security(get_current_user, scopes=["admin"])])


def unavailable() -> None:
    raise HTTPException(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        detail="Trading engine is not integrated. No trading operation was performed.",
    )


@router.post("/start")
async def start_engine() -> None:
    unavailable()


@router.post("/stop")
async def stop_engine() -> None:
    unavailable()


@router.get("/status")
async def get_engine_status() -> None:
    unavailable()
