"""
AlphaQuant AI - Live Trading Engine (Trading Engine)

Live trading engine orchestrator integrating broker adapters, real-time data feeds, signal generation, and risk guardrails.
"""

from __future__ import annotations

from decimal import Decimal
from typing import Dict, List, Optional
import logging

from alphaquant.domain.entities.order import Order
from alphaquant.domain.services.trading.broker_interface import AbstractBrokerInterface
from alphaquant.domain.services.trading.execution_engine import LiveExecutionEngine
from alphaquant.domain.services.trading.portfolio_manager import LivePortfolioManager
from alphaquant.domain.services.trading.risk_controls import RealTimeRiskControls
from alphaquant.domain.services.trading.signal_generator import SignalGenerator
from alphaquant.domain.services.trading.trade_validator import TradeValidator
from alphaquant.shared.kernel.types import OrderSide, OrderType, SignalType

logger = logging.getLogger(__name__)


class LiveTradingEngine:
    """
    Production Live Trading engine orchestrator.

    Attributes:
        broker: Injected AbstractBrokerInterface adapter.
    """

    def __init__(self, broker: AbstractBrokerInterface, initial_capital: Decimal = Decimal("100000.00")) -> None:
        self.broker = broker
        self.execution_engine = LiveExecutionEngine(broker=self.broker)
        self.portfolio_manager = LivePortfolioManager(initial_cash=initial_capital)
        self.risk_controls = RealTimeRiskControls()
        self.signal_generator = SignalGenerator()
        self.trade_validator = TradeValidator()

    async def start(self) -> bool:
        """Start live trading engine and connect to broker API."""
        logger.info("Starting LiveTradingEngine...")
        connected = await self.broker.connect()
        if not connected:
            logger.error("Failed to connect broker interface")
            return False
        logger.info("LiveTradingEngine active and connected to broker")
        return True

    async def stop(self) -> None:
        """Stop live trading engine and disconnect broker interface."""
        logger.info("Stopping LiveTradingEngine...")
        await self.broker.disconnect()
        logger.info("LiveTradingEngine stopped")

    async def execute_trade_signal(
        self,
        symbol: str,
        signal_type: SignalType,
        quantity: Decimal,
        order_type: OrderType = OrderType.MARKET,
        price: Optional[Decimal] = None,
    ) -> Optional[Order]:
        """
        Execute trade signal against live broker.

        Args:
            symbol: Ticker symbol.
            signal_type: Triggered SignalType.
            quantity: Order quantity.
            order_type: OrderType (MARKET, LIMIT, STOP).
            price: Order price.

        Returns:
            Executed Order entity or None if rejected.
        """
        if signal_type == SignalType.HOLD:
            return None

        # 1. Generate Signal
        signal = self.signal_generator.generate_signal(
            symbol=symbol,
            signal_type=signal_type,
            target_price=price,
        )

        # 2. Validate Signal
        is_val, val_reason = self.trade_validator.validate_signal(signal)
        if not is_val:
            logger.warning(f"Signal rejected by TradeValidator: {val_reason}")
            return None

        side = OrderSide.BUY if signal_type == SignalType.BUY else OrderSide.SELL
        order = Order(
            portfolio_id="live_portfolio",
            symbol=symbol.upper(),
            side=side,
            order_type=order_type,
            quantity=quantity,
            price=price,
        )

        # 3. Risk Controls Check
        is_approved, risk_reason = self.risk_controls.check_pre_trade_risk(order, self.portfolio_manager)
        if not is_approved:
            logger.error(f"Live order rejected by Risk Controls: {risk_reason}")
            return None

        # 4. Route Execution to Broker
        executed_order = await self.execution_engine.execute_order(order)
        return executed_order


__all__ = ["LiveTradingEngine"]
