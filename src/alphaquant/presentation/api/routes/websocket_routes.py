"""Trading streams stay closed until real sources and authentication are wired."""

from fastapi import APIRouter, WebSocket

router = APIRouter(prefix="/ws", tags=["Real-Time WebSockets"])


async def reject(websocket: WebSocket) -> None:
    await websocket.close(code=1008, reason="Trading stream unavailable")


@router.websocket("/market")
async def websocket_market_endpoint(websocket: WebSocket) -> None:
    await reject(websocket)


@router.websocket("/orders")
async def websocket_orders_endpoint(websocket: WebSocket) -> None:
    await reject(websocket)


@router.websocket("/positions")
async def websocket_positions_endpoint(websocket: WebSocket) -> None:
    await reject(websocket)
