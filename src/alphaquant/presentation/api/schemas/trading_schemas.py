"""
AlphaQuant AI - API Schemas (Pydantic V2 Models)

Request and Response DTOs for Trading API REST & WebSocket contracts.
"""

from __future__ import annotations

from decimal import Decimal
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


# --- Engine Schemas ---
class EngineStartRequest(BaseModel):
    broker: str = Field("paper", description="Broker adapter to connect ('paper', 'oanda', 'ibkr', 'mt5', 'fix', 'ccxt')")
    symbols: List[str] = Field(default_factory=lambda: ["EURUSD", "BTCUSD"], description="List of symbols to trade")
    strategy_id: str = Field("MOMENTUM_ALPHA_V1", description="Target strategy ID")


class EngineStatusResponse(BaseModel):
    is_running: bool = Field(..., description="Engine execution state")
    broker: str = Field(..., description="Active broker adapter")
    active_symbols: List[str] = Field(..., description="Subscribed symbols")
    uptime_seconds: float = Field(..., description="Uptime duration")
    timestamp: str = Field(..., description="ISO 8601 timestamp")


# --- Order Schemas ---
class OrderSubmitRequest(BaseModel):
    symbol: str = Field("EURUSD", description="Traded symbol")
    side: str = Field("BUY", description="Order direction ('BUY' or 'SELL')")
    order_type: str = Field("MARKET", description="Order type ('MARKET', 'LIMIT', 'STOP')")
    quantity: float = Field(10000.0, description="Order quantity")
    price: Optional[float] = Field(None, description="Limit price if LIMIT order")
    stop_loss: Optional[float] = Field(None, description="Stop loss price")
    take_profit: Optional[float] = Field(None, description="Take profit price")
    strategy_id: str = Field("MANUAL_DESK", description="Originating strategy ID")


class OrderResponse(BaseModel):
    success: bool
    order_id: str
    broker_order_id: Optional[str] = None
    symbol: str
    side: str
    order_type: str
    quantity: float
    status: str
    message: str
    timestamp: str


# --- Portfolio & Position Schemas ---
class PositionResponse(BaseModel):
    symbol: str
    side: str
    quantity: float
    entry_price: float
    current_price: float
    unrealized_pnl: float
    realized_pnl: float
    margin_used: float
    timestamp: str


class PortfolioResponse(BaseModel):
    total_equity: float
    cash_balance: float
    buying_power: float
    used_margin: float
    free_margin: float
    open_positions_count: int
    unrealized_pnl: float
    currency: str
    timestamp: str


# --- Performance & Signal Schemas ---
class PerformanceMetricsResponse(BaseModel):
    cagr: float
    sharpe_ratio: float
    sortino_ratio: float
    max_drawdown: float
    win_rate: float
    profit_factor: float
    total_trades: int
    net_profit: float
    timestamp: str


class SignalResponse(BaseModel):
    signal_id: str
    strategy_id: str
    symbol: str
    direction: str
    strength: float
    score: float
    timestamp: str
