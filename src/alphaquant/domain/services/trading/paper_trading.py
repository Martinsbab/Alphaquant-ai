"""
AlphaQuant AI - Paper Trading Engine (Trading Engine)

Orchestrates simulated paper trading using real-time market streams and virtual order execution.
"""

from __future__ import annotations

from decimal import Decimal
from typing import Dict, List, Optional
import logging

from alphaquant.domain.entities.order import Order
from alphaquant.domain.entities.signal import Signal
from alphaquant.domain.services.trading.broker_interface import SimulatedPaperBroker
from alphaquant.domain.services.trading.execution_engine import LiveExecutionEngine
from alphaquant.domain.services.trading.portfolio_manager import LivePortfolioManager
from alphaquant.domain.services.trading.risk_controls import RealTimeRiskControls
from alphaquant.domain.services.trading.signal_generator import SignalGenerator
from alphaquant.domain.services.trading.trade_validator import TradeValidator
from alphaquant.shared.kernel.types import OrderSide, OrderType, SignalType

logger = logging.getLogger(__name__)


class PaperTradingEngine:
    """
    Paper Trading engine running automated strategy simulations on live bar data.
    """

    def __init__(self, initial_capital: Decimal = Decimal("100000.00")) -> None:
        self.broker = SimulatedPaperBroker(initial_balance=initial_capital)
        self.execution_engine = LiveExecutionEngine(broker=self.broker)
        self.portfolio_manager = LivePortfolioManager(initial_cash=initial_capital)
        self.risk_controls = RealTimeRiskControls()
        self.signal_generator = SignalGenerator()
        self.trade_validator = TradeValidator()

    async def initialize(self) -> None:
        """Connect paper broker."""
        await self.broker.connect()

    async def process_market_bar(
        self,
        symbol: str,
        bar: Dict[str, float | Decimal],
        signal_type: SignalType = SignalType.HOLD,
        quantity: Decimal = Decimal("10"),
    ) -> Optional[Order]:
        """
        Process incoming market candle bar and execute paper trade if signal is generated.

        Args:
            symbol: Ticker symbol.
            bar: Dict with price data ('close', 'high', 'low', etc.).
            signal_type: Triggered SignalType (BUY, SELL, HOLD).
            quantity: Trade quantity.

        Returns:
            Executed Order entity or None.
        """
        close_p = Decimal(str(bar["close"]))
        self.portfolio_manager.update_mark_price(symbol, close_p)

        if signal_type == SignalType.HOLD:
            return None

        # 1. Generate Signal
        signal = self.signal_generator.generate_signal(
            symbol=symbol,
            signal_type=signal_type,
            target_price=close_p,
        )

        # 2. Validate Signal
        is_val, val_reason = self.trade_validator.validate_signal(signal)
        if not is_val:
            logger.info(f"Signal rejected: {val_reason}")
            return None

        side = OrderSide.BUY if signal_type == SignalType.BUY else OrderSide.SELL
        order = Order(
            portfolio_id="paper_portfolio",
            symbol=symbol,
            side=side,
            order_type=OrderType.MARKET,
            quantity=quantity,
            price=close_p,
        )

        # 3. Check Risk Controls
        is_approved, risk_reason = self.risk_controls.check_pre_trade_risk(order, self.portfolio_manager)
        if not is_approved:
            logger.warning(f"Order rejected by Risk Controls: {risk_reason}")
            return None

        # 4. Execute Paper Order
        executed_order = await self.execution_engine.execute_order(order)
        return executed_order

    async def shutdown(self) -> None:
        """Disconnect paper broker."""
        await self.broker.disconnect()


__all__ = ["PaperTradingEngine"]
