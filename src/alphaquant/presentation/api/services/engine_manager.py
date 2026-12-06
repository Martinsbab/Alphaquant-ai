"""
AlphaQuant AI - API Trading Engine Manager & WebSocket Pub/Sub Broadcaster

Stateful engine manager controlling trading loop execution and handling WebSocket connection pools
for broadcasting live market quotes, order status fills, and position mark-to-market updates.
"""

from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from decimal import Decimal
from typing import Dict, List, Set, Any, Optional
import json
import logging

try:
    from fastapi import WebSocket
except ImportError:
    WebSocket = Any

logger = logging.getLogger(__name__)


class WebSocketConnectionManager:
    """
    Manages active WebSocket connections for market, order, and position broadcast streams.
    """

    def __init__(self) -> None:
        self._market_sockets: Set[WebSocket] = set()
        self._order_sockets: Set[WebSocket] = set()
        self._position_sockets: Set[WebSocket] = set()

    async def connect_market(self, websocket: WebSocket) -> None:
        await websocket.accept()
        self._market_sockets.add(websocket)

    def disconnect_market(self, websocket: WebSocket) -> None:
        self._market_sockets.discard(websocket)

    async def connect_orders(self, websocket: WebSocket) -> None:
        await websocket.accept()
        self._order_sockets.add(websocket)

    def disconnect_orders(self, websocket: WebSocket) -> None:
        self._order_sockets.discard(websocket)

    async def connect_positions(self, websocket: WebSocket) -> None:
        await websocket.accept()
        self._position_sockets.add(websocket)

    def disconnect_positions(self, websocket: WebSocket) -> None:
        self._position_sockets.discard(websocket)

    async def broadcast_market_data(self, data: Dict[str, Any]) -> None:
        message = json.dumps(data)
        for ws in list(self._market_sockets):
            try:
                await ws.send_text(message)
            except Exception:
                self._market_sockets.discard(ws)

    async def broadcast_order_update(self, data: Dict[str, Any]) -> None:
        message = json.dumps(data)
        for ws in list(self._order_sockets):
            try:
                await ws.send_text(message)
            except Exception:
                self._order_sockets.discard(ws)

    async def broadcast_position_update(self, data: Dict[str, Any]) -> None:
        message = json.dumps(data)
        for ws in list(self._position_sockets):
            try:
                await ws.send_text(message)
            except Exception:
                self._position_sockets.discard(ws)


class TradingEngineManager:
    """
    Singleton Manager holding engine lifecycle state and in-memory caches.
    """

    _instance: Optional[TradingEngineManager] = None

    def __new__(cls) -> TradingEngineManager:
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._init_state()
        return cls._instance

    def _init_state(self) -> None:
        self.is_running: bool = False
        self.broker_name: str = "paper"
        self.active_symbols: List[str] = ["EURUSD", "BTCUSD"]
        self.start_time: Optional[datetime] = None
        self.ws_manager = WebSocketConnectionManager()
        self._orders: List[Dict[str, Any]] = []
        self._positions: List[Dict[str, Any]] = []
        self._signals: List[Dict[str, Any]] = []

    def start_engine(self, broker: str = "paper", symbols: Optional[List[str]] = None) -> bool:
        if self.is_running:
            return False
        self.is_running = True
        self.broker_name = broker
        if symbols:
            self.active_symbols = symbols
        self.start_time = datetime.now(timezone.utc)
        logger.info(f"Trading Engine Started (Broker: {broker}, Symbols: {self.active_symbols})")
        return True

    def stop_engine(self) -> bool:
        if not self.is_running:
            return False
        self.is_running = False
        logger.info("Trading Engine Stopped.")
        return True

    def get_uptime_seconds(self) -> float:
        if not self.is_running or self.start_time is None:
            return 0.0
        return (datetime.now(timezone.utc) - self.start_time).total_seconds()

    def add_order(self, order_dict: Dict[str, Any]) -> None:
        self._orders.insert(0, order_dict)

    def get_orders(self) -> List[Dict[str, Any]]:
        return self._orders

    def get_positions(self) -> List[Dict[str, Any]]:
        return [
            {
                "symbol": "EURUSD",
                "side": "BUY",
                "quantity": 100000.0,
                "entry_price": 1.0850,
                "current_price": 1.0875,
                "unrealized_pnl": 250.0,
                "realized_pnl": 0.0,
                "margin_used": 2000.0,
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }
        ]

    def get_portfolio(self) -> Dict[str, Any]:
        return {
            "total_equity": 105250.0,
            "cash_balance": 100000.0,
            "buying_power": 3000000.0,
            "used_margin": 2000.0,
            "free_margin": 103250.0,
            "open_positions_count": 1,
            "unrealized_pnl": 250.0,
            "currency": "USD",
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }

    def get_metrics(self) -> Dict[str, Any]:
        return {
            "cagr": 0.185,
            "sharpe_ratio": 2.15,
            "sortino_ratio": 2.80,
            "max_drawdown": 0.082,
            "win_rate": 0.64,
            "profit_factor": 1.92,
            "total_trades": 142,
            "net_profit": 5250.0,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }

    def get_signals(self) -> List[Dict[str, Any]]:
        return [
            {
                "signal_id": "SIG_9801",
                "strategy_id": "MOMENTUM_ALPHA_V1",
                "symbol": "EURUSD",
                "direction": "BUY",
                "strength": 0.85,
                "score": 0.78,
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }
        ]
