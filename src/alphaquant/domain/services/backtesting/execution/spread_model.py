"""
AlphaQuant AI - Backtesting Spread Models Module

Provides abstract spread model contracts and 4 dedicated spread implementations:
1. FixedSpreadModel (Fixed pips / bps spread)
2. HistoricalSpreadModel (Exact historical tick / order book spread data)
3. DynamicSpreadModel (Session-based & news event volatility dynamic spread)
4. BrokerSpreadModel (Broker tier profile with markup)
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import datetime, time
from typing import Dict, Optional


class AbstractSpreadModel(ABC):
    """Abstract Base Class for bid-ask spread models."""

    @abstractmethod
    def calculate_spread(
        self,
        mid_price: float,
        volatility: float = 0.01,
        timestamp: Optional[datetime] = None,
        symbol: Optional[str] = None,
        is_news_event: bool = False,
    ) -> float:
        """
        Calculate bid-ask spread width in absolute price terms.

        Args:
            mid_price: Asset mid price.
            volatility: Asset return volatility or standard deviation.
            timestamp: Market bar timestamp for session / historical lookup.
            symbol: Ticker symbol.
            is_news_event: True if news event volatility spike is active.

        Returns:
            Spread width in price terms (e.g. 0.00010 = 1 pip for EUR/USD).
        """
        pass


class FixedSpreadModel(AbstractSpreadModel):
    """
    Fixed pips or basis points bid-ask spread model.
    E.g. 1.0 pip = 0.00010 price width for EUR/USD.
    """

    def __init__(
        self,
        pips: Optional[float] = 1.0,
        spread_bps: Optional[float] = None,
        pip_size: float = 0.0001,
    ) -> None:
        self.pip_size = pip_size
        if spread_bps is not None:
            self.spread_bps = spread_bps
            self.use_bps = True
        else:
            self.pips = pips if pips is not None else 1.0
            self.use_bps = False

    def calculate_spread(
        self,
        mid_price: float,
        volatility: float = 0.01,
        timestamp: Optional[datetime] = None,
        symbol: Optional[str] = None,
        is_news_event: bool = False,
    ) -> float:
        if self.use_bps:
            return mid_price * (self.spread_bps / 10000.0)
        return self.pips * self.pip_size


class HistoricalSpreadModel(AbstractSpreadModel):
    """
    Historical bid-ask spread model using time-series lookup.
    """

    def __init__(
        self,
        spread_history: Optional[Dict[datetime, float]] = None,
        default_pips: float = 1.0,
        pip_size: float = 0.0001,
    ) -> None:
        self.spread_history = spread_history or {}
        self.default_pips = default_pips
        self.pip_size = pip_size

    def calculate_spread(
        self,
        mid_price: float,
        volatility: float = 0.01,
        timestamp: Optional[datetime] = None,
        symbol: Optional[str] = None,
        is_news_event: bool = False,
    ) -> float:
        if timestamp and timestamp in self.spread_history:
            return self.spread_history[timestamp]
        return self.default_pips * self.pip_size


class DynamicSpreadModel(AbstractSpreadModel):
    """
    Dynamic session-aware and volatility-adjusted spread model:
    - London Open: Tight spread (~0.6 pips)
    - Asian Session: Wider spread (~1.8 pips)
    - High-Impact News Events: Volatility spike spread (~5.5 pips)
    """

    def __init__(
        self,
        london_open_pips: float = 0.6,
        asian_session_pips: float = 1.8,
        news_event_pips: float = 5.5,
        default_pips: float = 1.0,
        pip_size: float = 0.0001,
        vol_multiplier: float = 5.0,
    ) -> None:
        self.london_open_pips = london_open_pips
        self.asian_session_pips = asian_session_pips
        self.news_event_pips = news_event_pips
        self.default_pips = default_pips
        self.pip_size = pip_size
        self.vol_multiplier = vol_multiplier

    def calculate_spread(
        self,
        mid_price: float,
        volatility: float = 0.01,
        timestamp: Optional[datetime] = None,
        symbol: Optional[str] = None,
        is_news_event: bool = False,
    ) -> float:
        # 1. News Event Volatility Spike
        if is_news_event:
            return self.news_event_pips * self.pip_size

        # 2. Market Session Check
        if timestamp:
            current_time = timestamp.time()
            # London Open (08:00 to 12:00 UTC)
            if time(8, 0) <= current_time <= time(12, 0):
                base_pips = self.london_open_pips
            # Asian Session (00:00 to 07:00 UTC)
            elif time(0, 0) <= current_time <= time(7, 0):
                base_pips = self.asian_session_pips
            else:
                base_pips = self.default_pips
        else:
            base_pips = self.default_pips

        # 3. Dynamic Volatility Adjustment
        vol_adjustment = (volatility - 0.01) * self.vol_multiplier * 10.0 if volatility > 0.01 else 0.0
        final_pips = max(0.1, base_pips + vol_adjustment)

        return final_pips * self.pip_size


# Alias for backward compatibility
VolatileSpreadModel = DynamicSpreadModel


class BrokerSpreadModel(AbstractSpreadModel):
    """
    Broker profile spread model (ECN, INSTITUTIONAL, STANDARD, RETAIL) with custom markup.
    """

    TIER_BASE_PIPS: Dict[str, float] = {
        "ECN": 0.2,
        "INSTITUTIONAL": 0.4,
        "STANDARD": 1.2,
        "RETAIL": 2.0,
    }

    def __init__(
        self,
        broker_tier: str = "ECN",
        markup_pips: float = 0.0,
        pip_size: float = 0.0001,
    ) -> None:
        self.broker_tier = broker_tier.upper()
        self.markup_pips = markup_pips
        self.pip_size = pip_size

    def calculate_spread(
        self,
        mid_price: float,
        volatility: float = 0.01,
        timestamp: Optional[datetime] = None,
        symbol: Optional[str] = None,
        is_news_event: bool = False,
    ) -> float:
        base = self.TIER_BASE_PIPS.get(self.broker_tier, 1.0)
        total_pips = base + self.markup_pips
        if is_news_event:
            total_pips *= 3.0  # News multiplier for retail/broker profiles
        return total_pips * self.pip_size


__all__ = [
    "AbstractSpreadModel",
    "FixedSpreadModel",
    "HistoricalSpreadModel",
    "DynamicSpreadModel",
    "VolatileSpreadModel",
    "BrokerSpreadModel",
]
