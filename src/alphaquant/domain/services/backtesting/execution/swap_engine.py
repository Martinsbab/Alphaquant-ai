"""
AlphaQuant AI - Backtesting Swap & Overnight Financing Engine Module

Simulates overnight financing / swap interest for positions held past market rollover:
1. Long Swap (Overnight financing debit / credit for BUY positions)
2. Short Swap (Overnight financing debit / credit for SELL positions)
3. Triple Wednesday Rollover (3x swap charge on Wednesday night for weekend T+2 settlement)
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, Optional, Tuple


@dataclass
class SwapRate:
    """
    Overnight swap rate parameters for a financial instrument.

    Attributes:
        symbol: Ticker symbol (e.g. "EUR/USD").
        long_swap_pips: Swap charge/credit per night for LONG positions (in pips).
        short_swap_pips: Swap charge/credit per night for SHORT positions (in pips).
        pip_size: Price value of 1 pip (e.g. 0.0001 for EUR/USD).
        triple_swap_day: Day of week for 3x weekend rollover (2 = Wednesday).
    """

    symbol: str
    long_swap_pips: float
    short_swap_pips: float
    pip_size: float = 0.0001
    triple_swap_day: int = 2  # 0=Monday, 1=Tuesday, 2=Wednesday, 3=Thursday, 4=Friday


@dataclass(frozen=True, slots=True)
class SwapCalculationResult:
    """
    Result of overnight swap financing calculation.
    """

    symbol: str
    is_long: bool
    quantity: float
    swap_pips: float
    multiplier: float
    swap_amount: float
    is_triple_day: bool
    timestamp: datetime


class AbstractSwapEngine(ABC):
    """Abstract Base Class for overnight financing / swap engines."""

    @abstractmethod
    def calculate_swap(
        self,
        symbol: str,
        is_long: bool,
        quantity: float,
        price: float,
        timestamp: datetime,
    ) -> SwapCalculationResult:
        """Calculate overnight swap fee / credit."""
        pass


class StandardSwapEngine(AbstractSwapEngine):
    """
    Standard Forex & CFD Swap Engine supporting pip rates and Triple Wednesday Rollover.
    """

    # Default institutional swap schedule (pips per night)
    DEFAULT_SWAP_RATES: Dict[str, SwapRate] = {
        "EUR/USD": SwapRate("EUR/USD", long_swap_pips=-0.65, short_swap_pips=0.15, pip_size=0.0001),
        "GBP/USD": SwapRate("GBP/USD", long_swap_pips=-0.45, short_swap_pips=-0.10, pip_size=0.0001),
        "USD/JPY": SwapRate("USD/JPY", long_swap_pips=1.20, short_swap_pips=-2.10, pip_size=0.01),
        "AUD/USD": SwapRate("AUD/USD", long_swap_pips=-0.30, short_swap_pips=0.05, pip_size=0.0001),
        "BTC/USD": SwapRate("BTC/USD", long_swap_pips=-5.00, short_swap_pips=-5.00, pip_size=1.0),
    }

    def __init__(self, custom_rates: Optional[Dict[str, SwapRate]] = None) -> None:
        self.swap_rates: Dict[str, SwapRate] = {**self.DEFAULT_SWAP_RATES}
        if custom_rates:
            self.swap_rates.update(custom_rates)

    def register_swap_rate(self, swap_rate: SwapRate) -> None:
        """Register or update swap rate config for a symbol."""
        self.swap_rates[swap_rate.symbol] = swap_rate

    def calculate_swap(
        self,
        symbol: str,
        is_long: bool,
        quantity: float,
        price: float,
        timestamp: datetime,
    ) -> SwapCalculationResult:
        """
        Calculate overnight swap charge/credit considering Triple Wednesday rollover.

        Args:
            symbol: Ticker symbol.
            is_long: True for LONG position, False for SHORT position.
            quantity: Position size / units.
            price: Current market price.
            timestamp: Date/time of market rollover.

        Returns:
            SwapCalculationResult detailing swap pips, multiplier, and monetary swap amount.
        """
        rate_config = self.swap_rates.get(
            symbol,
            SwapRate(symbol=symbol, long_swap_pips=-0.50, short_swap_pips=-0.50, pip_size=0.0001),
        )

        # 1. Determine Rollover Multiplier (Triple Wednesday)
        weekday = timestamp.weekday()
        is_triple_day = (weekday == rate_config.triple_swap_day)
        multiplier = 3.0 if is_triple_day else 1.0

        # 2. Select Swap Rate (Pips per night)
        base_swap_pips = rate_config.long_swap_pips if is_long else rate_config.short_swap_pips

        # 3. Total Effective Swap Amount
        total_swap_pips = base_swap_pips * multiplier
        swap_amount = quantity * total_swap_pips * rate_config.pip_size

        return SwapCalculationResult(
            symbol=symbol,
            is_long=is_long,
            quantity=quantity,
            swap_pips=round(total_swap_pips, 4),
            multiplier=multiplier,
            swap_amount=round(swap_amount, 4),
            is_triple_day=is_triple_day,
            timestamp=timestamp,
        )


class InterestRateDifferentialSwapModel(AbstractSwapEngine):
    """
    Interest Rate Differential Swap Engine.

    Calculates swap financing based on central bank interest rate differentials:
    Swap = Notional * ((Base Rate - Quote Rate - Broker Markup) / 365) * multiplier
    """

    def __init__(
        self,
        base_rate_pct: float = 0.0525,     # e.g. 5.25% Fed Rate
        quote_rate_pct: float = 0.0375,    # e.g. 3.75% ECB Rate
        broker_markup_pct: float = 0.005,  # e.g. 0.50% Broker spread markup
        triple_swap_day: int = 2,
    ) -> None:
        self.base_rate_pct = base_rate_pct
        self.quote_rate_pct = quote_rate_pct
        self.broker_markup_pct = broker_markup_pct
        self.triple_swap_day = triple_swap_day

    def calculate_swap(
        self,
        symbol: str,
        is_long: bool,
        quantity: float,
        price: float,
        timestamp: datetime,
    ) -> SwapCalculationResult:
        weekday = timestamp.weekday()
        is_triple_day = (weekday == self.triple_swap_day)
        multiplier = 3.0 if is_triple_day else 1.0

        notional = quantity * price
        if is_long:
            annual_rate = (self.base_rate_pct - self.quote_rate_pct) - self.broker_markup_pct
        else:
            annual_rate = (self.quote_rate_pct - self.base_rate_pct) - self.broker_markup_pct

        daily_rate = annual_rate / 365.0
        swap_amount = notional * daily_rate * multiplier

        return SwapCalculationResult(
            symbol=symbol,
            is_long=is_long,
            quantity=quantity,
            swap_pips=round(daily_rate * 10000.0, 4),
            multiplier=multiplier,
            swap_amount=round(swap_amount, 4),
            is_triple_day=is_triple_day,
            timestamp=timestamp,
        )


__all__ = [
    "SwapRate",
    "SwapCalculationResult",
    "AbstractSwapEngine",
    "StandardSwapEngine",
    "InterestRateDifferentialSwapModel",
]
