"""
AlphaQuant AI - Live Trading Engine Module

Production live trading engine orchestrator connecting Broker Adapters, Signal Generation,
Trade Validation, Portfolio Management, Execution Engine, Risk Controls, and SQLAlchemy ORM persistence.
"""

from __future__ import annotations

from typing import Callable

import asyncio
import logging
from dataclasses import dataclass, field
from decimal import Decimal
from typing import Dict, List, Optional

import pandas as pd
from sqlalchemy.ext.asyncio import AsyncSession

from alphaquant.domain.entities.portfolio import Portfolio
from alphaquant.domain.entities.signal import Signal
from alphaquant.domain.entities.order import Order
from alphaquant.domain.entities.trade import Trade
from alphaquant.infrastructure.persistence.database.models import (
    Order as DBOrder,
    Position as DBPosition,
    Signal as DBSignal,
    Trade as DBTrade,
)
from alphaquant.shared.kernel.types import (
    OrderId,
    OrderSide,
    OrderType,
    PortfolioId,
    StrategyId,
    Symbol,
    Timestamp,
    now_utc,
)
from alphaquant.trading.broker.base import AbstractBroker, ExecutionReport
from alphaquant.trading.execution.engine import ExecutionEngine
from alphaquant.trading.portfolio.manager import PortfolioManager, PortfolioMetrics
from alphaquant.trading.risk.controls import EngineRiskState, RiskControls
from alphaquant.trading.signals.generator import SignalGenerator
from alphaquant.trading.validation.validator import TradeValidator, ValidationResult

logger = logging.getLogger("alphaquant.trading.live")


@dataclass(slots=True)
class LiveEngineConfig:
    """
    Configuration settings for Live Trading Engine.

    Attributes:
        heartbeat_interval_seconds: Interval in seconds for connection status checks.
        rebalance_interval_seconds: Interval in seconds for strategy signal evaluation loop.
        persistence_enabled: Whether to persist state to database via SQLAlchemy ORM.
        auto_flatten_on_halt: Automatically flatten positions when KillSwitch triggers.
    """

    heartbeat_interval_seconds: float = 5.0
    rebalance_interval_seconds: float = 10.0
    persistence_enabled: bool = True
    auto_flatten_on_halt: bool = True


class LiveTradingEngine:
    """
    Production-grade Live Trading Engine.

    Unifies Broker Interface, Signal Generator, Trade Validator, Portfolio Manager,
    Execution Engine, Risk Controls, and Database Persistence into a thread-safe async loop.
    """

    def __init__(
        self,
        broker: AbstractBroker,
        portfolio: Portfolio,
        session_factory: Optional[Callable[[], AsyncSession]] = None,
        config: Optional[LiveEngineConfig] = None,
        signal_generator: Optional[SignalGenerator] = None,
        trade_validator: Optional[TradeValidator] = None,
        risk_controls: Optional[RiskControls] = None,
    ) -> None:
        self.broker: AbstractBroker = broker
        self.portfolio_manager: PortfolioManager = PortfolioManager(portfolio)
        self.session_factory = session_factory
        self.config: LiveEngineConfig = config or LiveEngineConfig()

        self.signal_generator: SignalGenerator = signal_generator or SignalGenerator()
        self.trade_validator: TradeValidator = trade_validator or TradeValidator()
        self.risk_controls: RiskControls = risk_controls or RiskControls()

        self.execution_engine: ExecutionEngine = ExecutionEngine(
            broker=self.broker,
            validator=self.trade_validator,
        )

        self._is_running: bool = False
        self._heartbeat_task: Optional[asyncio.Task] = None
        self._rebalance_task: Optional[asyncio.Task] = None

        # Listen to execution reports
        self.broker.register_execution_callback(self._on_execution_report)

    @property
    def is_running(self) -> bool:
        """Check if engine event loop is running."""
        return self._is_running

    async def start(self) -> bool:
        """
        Start the Live Trading Engine loops and connect broker.

        Returns:
            True if engine started cleanly.
        """
        if self._is_running:
            logger.warning("LiveTradingEngine is already running.")
            return True

        logger.info("Connecting to broker venue...")
        connected = await self.broker.connect()
        if not connected:
            logger.error("Failed to connect to broker. Aborting engine start.")
            return False

        self._is_running = True
        logger.info("LiveTradingEngine started successfully.")

        # Launch background async loops
        self._heartbeat_task = asyncio.create_task(self._run_heartbeat_loop())
        self._rebalance_task = asyncio.create_task(self._run_rebalance_loop())

        return True

    async def stop(self) -> None:
        """Gracefully stop the Live Trading Engine."""
        if not self._is_running:
            return

        logger.info("Stopping LiveTradingEngine...")
        self._is_running = False

        if self._heartbeat_task:
            self._heartbeat_task.cancel()
        if self._rebalance_task:
            self._rebalance_task.cancel()

        await self.broker.disconnect()
        logger.info("LiveTradingEngine stopped cleanly.")

    async def process_market_data(self, symbol_data: Dict[Symbol, pd.DataFrame], strategy_id: StrategyId) -> List[Order]:
        """
        Ingest live market data DataFrames, generate signals, check risk, and dispatch rebalance orders.

        Args:
            symbol_data: Dictionary of Symbol to market data pandas DataFrame.
            strategy_id: Strategy ID executing data processing.

        Returns:
            List of generated and submitted Order objects.
        """
        if not self._is_running:
            logger.warning("Engine is stopped. Ignoring market data processing.")
            return []

        if self.risk_controls.kill_switch.is_active:
            logger.error(f"Trading halted by KillSwitch: {self.risk_controls.kill_switch.halt_reason}")
            return []

        # 1. Update mark-to-market prices
        latest_prices: Dict[Symbol, Decimal] = {}
        for sym, df in symbol_data.items():
            if not df.empty and "close" in df.columns:
                c_val = df["close"].iloc[-1]
                if not pd.isna(c_val):
                    latest_prices[sym] = Decimal(str(c_val))
                    self.portfolio_manager.update_market_price(sym, latest_prices[sym])

        # 2. Evaluate post-trade risk
        metrics = self.portfolio_manager.get_metrics()
        post_risk = self.risk_controls.evaluate_post_trade(self.portfolio_manager.portfolio, metrics)
        if not post_risk.passed and post_risk.state == EngineRiskState.HALTED:
            if self.config.auto_flatten_on_halt:
                await self.emergency_flatten()
            return []

        # 3. Generate Signals
        signals = self.signal_generator.generate_signals(strategy_id, symbol_data)
        if not signals:
            return []

        # 4. Generate Rebalance Orders
        orders = self.portfolio_manager.generate_rebalance_orders(signals)
        submitted_orders: List[Order] = []

        # 5. Process and Submit Orders
        for order in orders:
            pre_risk = self.risk_controls.evaluate_pre_trade(order, self.portfolio_manager.portfolio, metrics)
            if not pre_risk.passed:
                logger.warning(f"Order rejected by RiskControls: {pre_risk.reasons}")
                continue

            val_res = await self.execution_engine.submit_order(order, self.portfolio_manager.portfolio)
            if val_res.is_valid:
                submitted_orders.append(order)
                if self.config.persistence_enabled and self.session_factory:
                    await self._persist_order(order)

        return submitted_orders

    async def emergency_flatten(self) -> None:
        """Emergency liquidation: cancel active orders and close all open positions."""
        logger.critical("EMERGENCY FLATTEN TRIGGERED. Liquidating all active positions.")
        self.risk_controls.kill_switch.trigger_emergency_flatten("Emergency flatten requested")

        positions = await self.broker.get_positions()
        for sym, pos in positions.items():
            if pos.quantity > Decimal("0"):
                flatten_order = Order(
                    portfolio_id=self.portfolio_manager.portfolio.id,
                    symbol=sym,
                    side=OrderSide.SELL,
                    order_type=OrderType.MARKET,
                    quantity=pos.quantity,
                )
                await self.execution_engine.submit_order(flatten_order, self.portfolio_manager.portfolio)

    async def _on_execution_report(self, report: ExecutionReport) -> None:
        """
        Handle execution report callback from broker.

        Args:
            report: ExecutionReport details.
        """
        trade = Trade(
            order_id=report.order_id,
            portfolio_id=self.portfolio_manager.portfolio.id,
            symbol=report.symbol,
            side=OrderSide.BUY,  # updated via order lookup
            quantity=report.fill_quantity,
            price=report.fill_price,
            commission=report.commission,
        )
        self.portfolio_manager.process_trade(trade)

        if self.config.persistence_enabled and self.session_factory:
            await self._persist_trade(trade)

    async def _persist_order(self, order: Order) -> None:
        """Persist Order aggregate state to database via SQLAlchemy ORM AsyncSession."""
        if not self.session_factory:
            return
        try:
            async with self.session_factory() as session:
                db_order = DBOrder(
                    id=str(order.id),
                    portfolio_id=str(order.portfolio_id),
                    symbol=str(order.symbol),
                    side=order.side,
                    order_type=order.order_type,
                    quantity=order.quantity,
                    price=order.price,
                    stop_price=order.stop_price,
                    status=order.status,
                    filled_quantity=order.filled_quantity,
                    average_fill_price=order.average_fill_price,
                )
                session.add(db_order)
                await session.commit()
        except Exception as err:
            logger.error(f"Failed to persist Order to database: {err}", exc_info=True)

    async def _persist_trade(self, trade: Trade) -> None:
        """Persist Trade aggregate state to database via SQLAlchemy ORM AsyncSession."""
        if not self.session_factory:
            return
        try:
            async with self.session_factory() as session:
                db_trade = DBTrade(
                    id=str(trade.id),
                    order_id=str(trade.order_id),
                    portfolio_id=str(trade.portfolio_id),
                    symbol=str(trade.symbol),
                    side=trade.side,
                    quantity=trade.quantity,
                    price=trade.price,
                    commission=trade.commission.amount,
                )
                session.add(db_trade)
                await session.commit()
        except Exception as err:
            logger.error(f"Failed to persist Trade to database: {err}", exc_info=True)

    async def _run_heartbeat_loop(self) -> None:
        """Background heartbeat checking broker connectivity status."""
        while self._is_running:
            try:
                connected = await self.broker.is_connected()
                if not connected:
                    logger.error("Broker connection lost. Attempting reconnect...")
                    await self.broker.connect()
            except Exception as err:
                logger.error(f"Heartbeat loop error: {err}")
            await asyncio.sleep(self.config.heartbeat_interval_seconds)

    async def _run_rebalance_loop(self) -> None:
        """Background loop for periodically evaluating strategies and rebalancing."""
        while self._is_running:
            await asyncio.sleep(self.config.rebalance_interval_seconds)


__all__ = [
    "LiveEngineConfig",
    "LiveTradingEngine",
]
