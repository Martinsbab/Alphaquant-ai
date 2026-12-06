"""
AlphaQuant AI - Sprint 9 Trading Sessions Module

Models global financial market trading sessions (Sydney, Tokyo, London, New York, and session overlaps)
and their dynamic impact on microstructure parameters:
- Bid-Ask Spread
- Return Volatility
- Market Liquidity Depth
- Execution Slippage
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, time
from enum import Enum, auto
from typing import Dict, List, Optional, Set, Tuple


class MarketSession(Enum):
    """Global Financial Market Trading Sessions."""

    SYDNEY = "Sydney"
    TOKYO = "Tokyo"
    LONDON = "London"
    NEW_YORK = "New York"


@dataclass(frozen=True, slots=True)
class SessionMicrostructureProfile:
    """
    Microstructure parameter multipliers for a session or overlap.

    Attributes:
        session_name: Name of active session / overlap.
        active_sessions: List of currently open session names.
        spread_multiplier: Multiplier for bid-ask spread (e.g. 0.6 = tight, 1.8 = wide).
        volatility_multiplier: Multiplier for market return volatility.
        liquidity_multiplier: Multiplier for order book / bar volume liquidity depth.
        slippage_multiplier: Multiplier for execution slippage / market impact.
    """

    session_name: str
    active_sessions: Tuple[str, ...]
    spread_multiplier: float
    volatility_multiplier: float
    liquidity_multiplier: float
    slippage_multiplier: float


class TradingSessionManager:
    """
    Global Trading Session Manager & Microstructure Evaluator.

    Monitors UTC market hours:
    - Sydney: 21:00 UTC - 06:00 UTC
    - Tokyo: 00:00 UTC - 09:00 UTC
    - London: 07:00 UTC - 16:00 UTC
    - New York: 12:00 UTC - 21:00 UTC
    - Overlaps: Sydney/Tokyo, Tokyo/London, London/New York (Peak Global Liquidity & Volatility)
    """

    # Pre-defined profiles for sessions and major overlaps
    PROFILES: Dict[str, SessionMicrostructureProfile] = {
        "London-New York Overlap": SessionMicrostructureProfile(
            session_name="London-New York Overlap",
            active_sessions=("London", "New York"),
            spread_multiplier=0.6,
            volatility_multiplier=1.8,
            liquidity_multiplier=2.5,
            slippage_multiplier=0.5,
        ),
        "Tokyo-London Overlap": SessionMicrostructureProfile(
            session_name="Tokyo-London Overlap",
            active_sessions=("Tokyo", "London"),
            spread_multiplier=0.9,
            volatility_multiplier=1.3,
            liquidity_multiplier=1.6,
            slippage_multiplier=0.8,
        ),
        "Sydney-Tokyo Overlap": SessionMicrostructureProfile(
            session_name="Sydney-Tokyo Overlap",
            active_sessions=("Sydney", "Tokyo"),
            spread_multiplier=1.4,
            volatility_multiplier=0.7,
            liquidity_multiplier=0.8,
            slippage_multiplier=1.3,
        ),
        "London": SessionMicrostructureProfile(
            session_name="London",
            active_sessions=("London",),
            spread_multiplier=0.8,
            volatility_multiplier=1.4,
            liquidity_multiplier=1.5,
            slippage_multiplier=0.8,
        ),
        "New York": SessionMicrostructureProfile(
            session_name="New York",
            active_sessions=("New York",),
            spread_multiplier=0.9,
            volatility_multiplier=1.3,
            liquidity_multiplier=1.4,
            slippage_multiplier=0.9,
        ),
        "Tokyo": SessionMicrostructureProfile(
            session_name="Tokyo",
            active_sessions=("Tokyo",),
            spread_multiplier=1.3,
            volatility_multiplier=0.8,
            liquidity_multiplier=0.7,
            slippage_multiplier=1.2,
        ),
        "Sydney": SessionMicrostructureProfile(
            session_name="Sydney",
            active_sessions=("Sydney",),
            spread_multiplier=1.8,
            volatility_multiplier=0.6,
            liquidity_multiplier=0.4,
            slippage_multiplier=1.5,
        ),
        "Off-Hours": SessionMicrostructureProfile(
            session_name="Off-Hours",
            active_sessions=(),
            spread_multiplier=2.2,
            volatility_multiplier=0.4,
            liquidity_multiplier=0.2,
            slippage_multiplier=2.0,
        ),
    }

    def get_active_sessions(self, timestamp: datetime) -> List[MarketSession]:
        """
        Determine active market sessions for a given UTC timestamp.
        """
        t = timestamp.time()
        active: List[MarketSession] = []

        # Sydney (21:00 to 06:00 UTC)
        if t >= time(21, 0) or t <= time(6, 0):
            active.append(MarketSession.SYDNEY)

        # Tokyo (00:00 to 09:00 UTC)
        if time(0, 0) <= t <= time(9, 0):
            active.append(MarketSession.TOKYO)

        # London (07:00 to 16:00 UTC)
        if time(7, 0) <= t <= time(16, 0):
            active.append(MarketSession.LONDON)

        # New York (12:00 to 21:00 UTC)
        if time(12, 0) <= t <= time(21, 0):
            active.append(MarketSession.NEW_YORK)

        return active

    def get_microstructure_profile(self, timestamp: datetime) -> SessionMicrostructureProfile:
        """
        Get current session microstructure profile (Spread, Volatility, Liquidity, Slippage).
        """
        active_sessions = set(s.value for s in self.get_active_sessions(timestamp))

        if "London" in active_sessions and "New York" in active_sessions:
            return self.PROFILES["London-New York Overlap"]

        if "Tokyo" in active_sessions and "London" in active_sessions:
            return self.PROFILES["Tokyo-London Overlap"]

        if "Sydney" in active_sessions and "Tokyo" in active_sessions:
            return self.PROFILES["Sydney-Tokyo Overlap"]

        if "London" in active_sessions:
            return self.PROFILES["London"]

        if "New York" in active_sessions:
            return self.PROFILES["New York"]

        if "Tokyo" in active_sessions:
            return self.PROFILES["Tokyo"]

        if "Sydney" in active_sessions:
            return self.PROFILES["Sydney"]

        return self.PROFILES["Off-Hours"]


__all__ = [
    "MarketSession",
    "SessionMicrostructureProfile",
    "TradingSessionManager",
]
