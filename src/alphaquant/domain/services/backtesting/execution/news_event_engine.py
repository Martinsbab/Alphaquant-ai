"""
AlphaQuant AI - Sprint 10 News Events Engine Module

Models high-impact economic news releases (Interest Rate Decisions, CPI, Non-Farm Payrolls, GDP)
and their dynamic impact on execution microstructure:
- Spread widens (e.g. 5.5x expansion during Central Bank Interest Rate / NFP events)
- Slippage increases (e.g. 5.0x market impact)
- Liquidity drops (e.g. 85% liquidity withdrawal)
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Dict, List, Optional, Tuple


class NewsImpactLevel(Enum):
    """Economic news event impact classification."""

    LOW = "LOW"            # e.g. Minor sentiment surveys
    MEDIUM = "MEDIUM"      # e.g. Retail Sales, PMI releases
    HIGH = "HIGH"          # e.g. CPI Inflation, GDP releases
    CRITICAL = "CRITICAL"  # e.g. Interest Rate Decisions, Non-Farm Payrolls (NFP)


@dataclass
class NewsEvent:
    """
    Economic news release event definition.

    Attributes:
        event_id: Unique event identifier.
        title: Event name (e.g. "FOMC Interest Rate Decision", "Non-Farm Payrolls", "CPI Inflation").
        currency: Impacted currency / asset (e.g. "USD", "EUR", "GBP", "ALL").
        impact_level: NewsImpactLevel (LOW, MEDIUM, HIGH, CRITICAL).
        event_time: UTC timestamp of scheduled release.
        pre_event_window_minutes: Minutes prior to release where liquidity thins.
        post_event_window_minutes: Minutes after release where volatility / spread peaks.
    """

    event_id: str
    title: str
    currency: str
    impact_level: NewsImpactLevel
    event_time: datetime
    pre_event_window_minutes: int = 15
    post_event_window_minutes: int = 30


@dataclass(frozen=True, slots=True)
class NewsMicrostructureMultipliers:
    """
    Microstructure parameter multipliers active during news events.
    """

    is_news_active: bool
    active_events: Tuple[str, ...]
    max_impact_level: str
    spread_multiplier: float
    slippage_multiplier: float
    liquidity_multiplier: float
    volatility_multiplier: float


class NewsEventEngine:
    """
    High-Impact News Event Simulator & Economic Calendar Evaluator.

    Simulates realistic execution conditions during news releases:
    - Interest Rate Decisions
    - CPI Inflation Data
    - Non-Farm Payrolls (NFP)
    - GDP Releases
    """

    # Multipliers per impact level
    IMPACT_PROFILES: Dict[NewsImpactLevel, Dict[str, float]] = {
        NewsImpactLevel.LOW: {
            "spread_multiplier": 1.2,
            "slippage_multiplier": 1.2,
            "liquidity_multiplier": 0.85,
            "volatility_multiplier": 1.2,
        },
        NewsImpactLevel.MEDIUM: {
            "spread_multiplier": 1.8,
            "slippage_multiplier": 1.8,
            "liquidity_multiplier": 0.60,
            "volatility_multiplier": 1.8,
        },
        NewsImpactLevel.HIGH: {
            "spread_multiplier": 3.5,
            "slippage_multiplier": 3.0,
            "liquidity_multiplier": 0.30,
            "volatility_multiplier": 2.8,
        },
        NewsImpactLevel.CRITICAL: {
            "spread_multiplier": 5.5,
            "slippage_multiplier": 5.0,
            "liquidity_multiplier": 0.15,
            "volatility_multiplier": 4.0,
        },
    }

    def __init__(self, events: Optional[List[NewsEvent]] = None) -> None:
        self._events: List[NewsEvent] = events or []

    def register_news_event(self, event: NewsEvent) -> None:
        """Register a new economic release event."""
        self._events.append(event)

    def load_calendar(self, events: List[NewsEvent]) -> None:
        """Load economic news event calendar."""
        self._events.extend(events)

    def get_active_news_events(
        self,
        timestamp: datetime,
        symbol: str = "EUR/USD",
    ) -> List[NewsEvent]:
        """
        Find all active news events affecting the symbol at the given timestamp.
        """
        active: List[NewsEvent] = []
        symbol_upper = symbol.upper()

        for event in self._events:
            # Check currency relevance (match exact currency or currency within pair symbol, e.g. USD in EUR/USD)
            if event.currency != "ALL" and event.currency.upper() not in symbol_upper:
                continue

            start_window = event.event_time - timedelta(minutes=event.pre_event_window_minutes)
            end_window = event.event_time + timedelta(minutes=event.post_event_window_minutes)

            if start_window <= timestamp <= end_window:
                active.append(event)

        return active

    def get_news_multipliers(
        self,
        timestamp: datetime,
        symbol: str = "EUR/USD",
    ) -> NewsMicrostructureMultipliers:
        """
        Calculate combined news microstructure multipliers for spread, slippage, liquidity, and volatility.
        """
        active_events = self.get_active_news_events(timestamp, symbol)

        if not active_events:
            return NewsMicrostructureMultipliers(
                is_news_active=False,
                active_events=(),
                max_impact_level="NONE",
                spread_multiplier=1.0,
                slippage_multiplier=1.0,
                liquidity_multiplier=1.0,
                volatility_multiplier=1.0,
            )

        # Select event with highest impact
        highest_event = max(
            active_events,
            key=lambda e: list(NewsImpactLevel).index(e.impact_level),
        )
        profile = self.IMPACT_PROFILES[highest_event.impact_level]

        return NewsMicrostructureMultipliers(
            is_news_active=True,
            active_events=tuple(e.title for e in active_events),
            max_impact_level=highest_event.impact_level.value,
            spread_multiplier=profile["spread_multiplier"],
            slippage_multiplier=profile["slippage_multiplier"],
            liquidity_multiplier=profile["liquidity_multiplier"],
            volatility_multiplier=profile["volatility_multiplier"],
        )


__all__ = [
    "NewsImpactLevel",
    "NewsEvent",
    "NewsMicrostructureMultipliers",
    "NewsEventEngine",
]
