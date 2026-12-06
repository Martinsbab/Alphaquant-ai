"""
AlphaQuant AI - Execution Simulator Orchestrator Module

Combines fill engine, slippage, spread, commission, liquidity caps, latency,
partial fill engine, and order lifecycle management into a unified execution simulator.

Implements the 4-step Price Execution Pipeline:
Requested Price → Spread → Market Impact → Latency → Actual Fill Price
"""

from __future__ import annotations

import time
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from decimal import Decimal
from typing import Any, Dict, List, Optional, Tuple

import pandas as pd

from alphaquant.domain.entities.trade import Trade
from alphaquant.domain.services.backtesting.execution.commission_model import (
    AbstractCommissionModel,
    PercentageCommissionModel,
)
from alphaquant.domain.services.backtesting.execution.fill_engine import (
    FillEngine,
    OrderSide,
    OrderType,
    SimulatedOrder,
    TimeInForce,
)
from alphaquant.domain.services.backtesting.execution.latency_model import (
    AbstractLatencyModel,
    FixedLatencyModel,
)
from alphaquant.domain.services.backtesting.execution.liquidity_model import (
    AbstractLiquidityModel,
    VolumePercentageLiquidityModel,
)
from alphaquant.domain.services.backtesting.execution.partial_fill_engine import PartialFillEngine
from alphaquant.domain.services.backtesting.execution.slippage_model import (
    AbstractSlippageModel,
    FixedSlippageModel,
    PercentageSlippageModel,
)
from alphaquant.domain.services.backtesting.execution.spread_model import (
    AbstractSpreadModel,
    FixedSpreadModel,
)
from alphaquant.shared.kernel.types import (
    Currency,
    Money,
    OrderId,
    OrderStatus,
    PortfolioId,
    Symbol,
    Timestamp,
    TradeId,
)


class FillTuple(tuple):
    """Tuple subclass returning (fill_price, fill_quantity, commission) for backwards compatibility."""

    def __new__(
        cls,
        fill_price: Decimal,
        fill_quantity: Decimal,
        commission: Decimal,
        trade: Optional[Trade] = None,
    ):
        inst = super().__new__(cls, (fill_price, fill_quantity, commission))
        inst.fill_price = fill_price
        inst.fill_quantity = fill_quantity
        inst.commission = commission
        inst.trade = trade
        return inst

    @property
    def price(self) -> Decimal:
        return self[0]

    @property
    def quantity(self) -> Decimal:
        return self[1]


@dataclass(frozen=True, slots=True)
class SimulatedFill:
    """
    Simulated execution fill record holding full price transformation pipeline metrics.
    """

    fill_id: str
    order_id: str
    symbol: str
    side: OrderSide
    quantity: float
    price: float
    requested_price: float = 0.0
    spread_cost: float = 0.0
    market_impact: float = 0.0
    latency_delay_ms: float = 0.0
    commission: float = 0.0
    slippage: float = 0.0
    timestamp: float = 0.0

    @property
    def actual_fill_price(self) -> float:
        """Alias for final execution price."""
        return self.price

    @property
    def pip_difference(self) -> float:
        """Calculate pip / price difference between requested price and actual fill price."""
        return abs(self.price - self.requested_price)


class ExecutionSimulator:
    """
    Comprehensive Execution Simulator for Backtesting.

    Simulates the 4-step Price Execution Pipeline:
    Requested Price → Spread → Market Impact → Latency → Actual Fill Price
    """

    def __init__(
        self,
        slippage_model: Optional[AbstractSlippageModel] = None,
        spread_model: Optional[AbstractSpreadModel] = None,
        commission_model: Optional[AbstractCommissionModel] = None,
        liquidity_model: Optional[AbstractLiquidityModel] = None,
        latency_model: Optional[AbstractLatencyModel] = None,
        slippage_pct: Optional[Any] = None,
        commission_rate: Optional[Any] = None,
        min_commission: Optional[Any] = None,
    ) -> None:
        if slippage_model is None and slippage_pct is not None:
            pct_val = float(slippage_pct)
            slippage_model = PercentageSlippageModel(percentage=pct_val)
            if spread_model is None:
                spread_model = FixedSpreadModel(spread_bps=0.0)

        if commission_model is None and commission_rate is not None:
            pct_comm = float(commission_rate)
            min_comm = float(min_commission) if min_commission is not None else 0.0
            commission_model = PercentageCommissionModel(pct=pct_comm, min_fee=min_comm)

        self.slippage_model = slippage_model or FixedSlippageModel(fixed_amount=0.00023)
        self.spread_model = spread_model or FixedSpreadModel(spread_bps=0.0)
        self.commission_model = commission_model or PercentageCommissionModel(pct=0.001)
        self.liquidity_model = liquidity_model or VolumePercentageLiquidityModel(max_volume_pct=0.10)
        self.latency_model = latency_model or FixedLatencyModel(latency_ms=50.0)

        self.fill_engine = FillEngine()
        self.partial_fill_engine = PartialFillEngine()

        self._active_orders: List[SimulatedOrder] = []
        self._execution_history: List[SimulatedFill] = []

    def submit_order(self, order: SimulatedOrder) -> SimulatedOrder:
        """Submit a new order to the simulator with validation and latency delay initialization."""
        if order.quantity <= 0:
            order.status = "REJECTED"
            return order

        if order.order_type in (OrderType.LIMIT, OrderType.STOP_LIMIT) and (order.price is None or order.price <= 0):
            order.status = "REJECTED"
            return order

        latency = self.latency_model.calculate_latency_seconds()
        order.timestamp = time.time() + latency
        order.status = "SUBMITTED"

        self._active_orders.append(order)
        return order

    def execute_order(
        self,
        order: Any,
        market_bar: Any = None,
        current_bar: Any = None,
        timestamp: Optional[datetime] = None,
        **kwargs: Any,
    ) -> FillTuple:
        """Backward-compatible execute_order helper returning (fill_price, fill_quantity, commission)."""
        bar_data = current_bar if current_bar is not None else market_bar
        if isinstance(bar_data, dict):
            price_val = float(bar_data.get("open", bar_data.get("close", 100.0)))
            vol_val = float(bar_data.get("volume", 1000.0))
        elif hasattr(bar_data, "open"):
            price_val = float(getattr(bar_data, "open", 100.0))
            vol_val = float(getattr(bar_data, "volume", 1000.0))
        elif bar_data is not None:
            price_val = float(bar_data)
            vol_val = 1000.0
        else:
            price_val = float(getattr(order, "price", 100.0) or 100.0)
            vol_val = 1000.0

        qty = float(getattr(order, "quantity", 1.0))
        side = getattr(order, "side", OrderSide.BUY)
        is_buy = str(side).upper().endswith("BUY")

        spread = self.spread_model.calculate_spread(price_val, timestamp=timestamp)
        half_spread = spread / 2.0
        spread_price = price_val + half_spread if is_buy else price_val - half_spread

        impact = self.slippage_model.calculate_slippage(spread_price, qty, vol_val, is_buy)
        actual_fill_price = spread_price + impact
        commission_fee = self.commission_model.calculate_commission(actual_fill_price, qty)

        fill_p_dec = Decimal(str(round(actual_fill_price, 5)))
        fill_q_dec = Decimal(str(qty))
        comm_dec = Decimal(str(round(commission_fee, 4)))

        order_id = getattr(order, "id", str(uuid.uuid4()))
        symbol = getattr(order, "symbol", "EURUSD")

        if hasattr(order, "status"):
            order.status = OrderStatus.FILLED
        if hasattr(order, "filled_quantity"):
            order.filled_quantity = fill_q_dec
        if hasattr(order, "average_fill_price"):
            order.average_fill_price = fill_p_dec

        trade = Trade(
            id=TradeId(str(uuid.uuid4())),
            order_id=OrderId(str(order_id)),
            portfolio_id=PortfolioId("default_portfolio"),
            symbol=Symbol(str(symbol)),
            side=side if isinstance(side, OrderSide) else (OrderSide.BUY if is_buy else OrderSide.SELL),
            quantity=fill_q_dec,
            price=fill_p_dec,
            executed_at=Timestamp(timestamp or datetime.now(timezone.utc)),
            commission=Money(amount=comm_dec, currency=Currency("USD")),
        )

        return FillTuple(fill_p_dec, fill_q_dec, comm_dec, trade)

    def process_bar(
        self,
        symbol: str,
        bar_open: float,
        bar_high: float,
        bar_low: float,
        bar_close: float,
        bar_volume: float,
        atr: Optional[float] = None,
        volatility: Optional[float] = None,
        timestamp: Optional[datetime] = None,
        is_news_event: bool = False,
    ) -> List[SimulatedFill]:
        """
        Process current market bar through fill engine and 4-step Price Execution Pipeline.
        """
        fills: List[SimulatedFill] = []
        remaining_active: List[SimulatedOrder] = []

        sorted_orders = sorted(self._active_orders, key=lambda o: o.queue_position)

        for order in sorted_orders:
            if order.symbol != symbol or order.status in ("FILLED", "REJECTED", "EXPIRED", "CANCELLED"):
                remaining_active.append(order)
                continue

            is_matched, base_price, _ = self.fill_engine.evaluate_order_matching(
                order, bar_open, bar_high, bar_low, bar_close
            )

            if not is_matched:
                remaining_active.append(order)
                continue

            requested_price = order.price if (order.price is not None and order.price > 0) else base_price

            spread = self.spread_model.calculate_spread(
                mid_price=requested_price,
                volatility=volatility or 0.01,
                timestamp=timestamp,
                symbol=symbol,
                is_news_event=is_news_event,
            )
            half_spread = spread / 2.0
            is_buy = order.side == OrderSide.BUY
            spread_adjusted_price = requested_price + half_spread if is_buy else requested_price - half_spread

            max_liquidity = self.liquidity_model.get_max_fill_quantity(bar_volume, order.remaining_quantity)
            is_fok = order.time_in_force == TimeInForce.FOK

            fill_qty, new_rem_qty, fill_status = self.partial_fill_engine.process_partial_fill(
                remaining_quantity=order.remaining_quantity,
                available_liquidity=max_liquidity,
                is_fok=is_fok,
            )

            if fill_status == "REJECTED_FOK":
                order.status = "REJECTED"
                continue

            if fill_qty <= 0:
                if order.time_in_force == TimeInForce.IOC:
                    order.status = "EXPIRED"
                else:
                    remaining_active.append(order)
                continue

            market_impact = self.slippage_model.calculate_slippage(
                price=spread_adjusted_price,
                quantity=fill_qty,
                volume=bar_volume,
                is_buy=is_buy,
                atr=atr,
                volatility=volatility,
            )
            impact_adjusted_price = spread_adjusted_price + market_impact

            latency_sec = self.latency_model.calculate_latency_seconds()
            latency_ms = latency_sec * 1000.0
            latency_drift = (latency_sec * 0.0001 * requested_price) if is_buy else (-latency_sec * 0.0001 * requested_price)
            actual_fill_price = impact_adjusted_price + latency_drift

            is_maker = order.order_type == OrderType.LIMIT
            commission = self.commission_model.calculate_commission(
                price=actual_fill_price,
                quantity=fill_qty,
                is_maker=is_maker,
            )

            order.filled_quantity += fill_qty
            if order.remaining_quantity <= 1e-6:
                order.status = "FILLED"
            else:
                order.status = "PARTIALLY_FILLED"
                if order.time_in_force == TimeInForce.IOC:
                    order.status = "EXPIRED"
                else:
                    remaining_active.append(order)

            fill_record = SimulatedFill(
                fill_id=str(uuid.uuid4()),
                order_id=order.order_id,
                symbol=symbol,
                side=order.side,
                quantity=fill_qty,
                price=round(actual_fill_price, 5),
                requested_price=round(requested_price, 5),
                spread_cost=round(half_spread, 5),
                market_impact=round(market_impact, 5),
                latency_delay_ms=round(latency_ms, 2),
                commission=round(commission, 4),
                slippage=round(market_impact, 5),
                timestamp=time.time(),
            )

            fills.append(fill_record)
            self._execution_history.append(fill_record)

        self._active_orders = remaining_active
        return fills


__all__ = [
    "FillTuple",
    "SimulatedFill",
    "ExecutionSimulator",
]
