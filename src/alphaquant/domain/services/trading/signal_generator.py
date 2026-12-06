"""
AlphaQuant AI - Signal Generator (Trading Engine)

Generates executable Signal domain entities from ML predictions and technical setups.
"""

from __future__ import annotations

from decimal import Decimal
from typing import Optional
import logging

from alphaquant.domain.entities.signal import Signal
from alphaquant.shared.kernel.types import SignalDirection, SignalType, StrategyId, Symbol

logger = logging.getLogger(__name__)


class SignalGenerator:
    """
    Service for constructing quantitative trading signals.
    """

    def generate_signal(
        self,
        symbol: str,
        signal_type: SignalType,
        strength: Decimal = Decimal("1.0"),
        target_price: Optional[Decimal] = None,
        stop_loss_price: Optional[Decimal] = None,
        take_profit_price: Optional[Decimal] = None,
        strategy_id: Optional[str] = None,
        timeframe: str = "1d",
    ) -> Signal:
        """
        Construct a new Signal domain entity.

        Args:
            symbol: Ticker symbol.
            signal_type: SignalType (BUY, SELL, HOLD).
            strength: Signal confidence/strength decimal [0, 1].
            target_price: Proposed entry price.
            stop_loss_price: Stop loss price level.
            take_profit_price: Take profit price level.
            strategy_id: Strategy identifier.
            timeframe: Timeframe interval string.

        Returns:
            Constructed Signal domain entity.
        """
        if signal_type == SignalType.BUY:
            direction = SignalDirection.LONG
        elif signal_type == SignalType.SELL:
            direction = SignalDirection.SHORT
        else:
            direction = SignalDirection.FLAT

        strat_id = StrategyId(strategy_id) if strategy_id else None

        signal = Signal(
            strategy_id=strat_id,
            symbol=Symbol(symbol.upper()),
            direction=direction,
            signal_type=signal_type,
            strength=strength,
            price=target_price,
            target_price=target_price,
            stop_loss_price=stop_loss_price,
            take_profit_price=take_profit_price,
            timeframe=timeframe,
        )
        logger.info(f"Generated signal {signal.id} for {signal.symbol}: {signal.signal_type.value} (strength: {signal.strength})")
        return signal


__all__ = ["SignalGenerator"]
