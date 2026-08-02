"""
AlphaQuant AI - Market Data Value Objects

Immutable value objects for market data: OHLCV bars, ticks, order book snapshots,
and market snapshots.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from typing import Optional

from alphaquant.domain.value_objects.money import Price, Quantity
from alphaquant.domain.value_objects.identifiers import SymbolId
from alphaquant.shared.kernel.utils import to_decimal, now_utc


@dataclass(frozen=True, slots=True)
class OHLCV:
    """
    Open, High, Low, Close, Volume bar data.

    Immutable representation of a single timeframe bar.
    """

    open: Price
    high: Price
    low: Price
    close: Price
    volume: Quantity

    vwap: Optional[Price] = None
    trade_count: Optional[int] = None

    def __post_init__(self) -> None:
        """Validate OHLCV relationships."""
        if not (self.low.value <= self.open.value <= self.high.value):
            raise ValueError("Open price must be between low and high")
        if not (self.low.value <= self.close.value <= self.high.value):
            raise ValueError("Close price must be between low and high")
        if self.volume.value < 0:
            raise ValueError("Volume cannot be negative")

    @classmethod
    def from_raw(
        cls,
        open_price: Decimal | float,
        high_price: Decimal | float,
        low_price: Decimal | float,
        close_price: Decimal | float,
        volume: Decimal | float,
        currency: str = "USD",
        vwap: Decimal | float | None = None,
        trade_count: int | None = None,
    ) -> OHLCV:
        """Create OHLCV from raw values."""
        return cls(
            open=Price(value=to_decimal(open_price), currency=currency),
            high=Price(value=to_decimal(high_price), currency=currency),
            low=Price(value=to_decimal(low_price), currency=currency),
            close=Price(value=to_decimal(close_price), currency=currency),
            volume=Quantity(value=to_decimal(volume)),
            vwap=Price(value=to_decimal(vwap), currency=currency) if vwap is not None else None,
            trade_count=trade_count,
        )

    @property
    def is_bullish(self) -> bool:
        """Check if bar is bullish (close > open)."""
        return self.close.value > self.open.value

    @property
    def is_bearish(self) -> bool:
        """Check if bar is bearish (close < open)."""
        return self.close.value < self.open.value

    @property
    def body_size(self) -> Decimal:
        """Size of the candle body."""
        return abs(self.close.value - self.open.value)

    @property
    def upper_wick(self) -> Decimal:
        """Upper wick size."""
        return self.high.value - max(self.open.value, self.close.value)

    @property
    def lower_wick(self) -> Decimal:
        """Lower wick size."""
        return min(self.open.value, self.close.value) - self.low.value

    @property
    def range(self) -> Decimal:
        """Total price range (high - low)."""
        return self.high.value - self.low.value

    def __str__(self) -> str:
        return f"OHLCV(O={self.open}, H={self.high}, L={self.low}, C={self.close}, V={self.volume})"


@dataclass(frozen=True, slots=True)
class Bar:
    """
    Complete bar with timestamp and symbol.

    Represents a single timeframe bar for a specific symbol.
    """

    symbol: SymbolId
    timeframe: str  # e.g., "1m", "5m", "1h", "1d"
    timestamp: datetime  # Bar open time (UTC)
    ohlcv: OHLCV
    exchange: str = "NASDAQ"
    source: str = "unknown"
    is_complete: bool = True  # False for currently forming bar

    @classmethod
    def from_raw(
        cls,
        symbol: str,
        timeframe: str,
        timestamp: datetime,
        open_price: Decimal | float,
        high_price: Decimal | float,
        low_price: Decimal | float,
        close_price: Decimal | float,
        volume: Decimal | float,
        currency: str = "USD",
        exchange: str = "NASDAQ",
        source: str = "unknown",
        vwap: Decimal | float | None = None,
        trade_count: int | None = None,
        is_complete: bool = True,
    ) -> Bar:
        """Create Bar from raw values."""
        ohlcv = OHLCV.from_raw(
            open_price=open_price,
            high_price=high_price,
            low_price=low_price,
            close_price=close_price,
            volume=volume,
            currency=currency,
            vwap=vwap,
            trade_count=trade_count,
        )
        return cls(
            symbol=SymbolId.from_symbol(symbol),
            timeframe=timeframe,
            timestamp=timestamp,
            ohlcv=ohlcv,
            exchange=exchange,
            source=source,
            is_complete=is_complete,
        )

    @property
    def close_price(self) -> Price:
        """Get close price."""
        return self.ohlcv.close

    @property
    def volume(self) -> Quantity:
        """Get volume."""
        return self.ohlcv.volume

    def __str__(self) -> str:
        return f"Bar({self.symbol} {self.timeframe} @ {self.timestamp}: {self.ohlcv})"


@dataclass(frozen=True, slots=True)
class Tick:
    """
    Individual trade tick.

    Represents a single trade execution.
    """

    symbol: SymbolId
    timestamp: datetime
    price: Price
    quantity: Quantity
    side: str  # "buy" or "sell"
    exchange: str = "NASDAQ"
    trade_id: Optional[str] = None

    @classmethod
    def from_raw(
        cls,
        symbol: str,
        timestamp: datetime,
        price: Decimal | float,
        quantity: Decimal | float,
        side: str,
        currency: str = "USD",
        exchange: str = "NASDAQ",
        trade_id: str | None = None,
    ) -> Tick:
        """Create Tick from raw values."""
        return cls(
            symbol=SymbolId.from_symbol(symbol),
            timestamp=timestamp,
            price=Price(value=to_decimal(price), currency=currency),
            quantity=Quantity(value=to_decimal(quantity)),
            side=side.lower(),
            exchange=exchange,
            trade_id=trade_id,
        )

    def __str__(self) -> str:
        return f"Tick({self.symbol} @ {self.timestamp}: {self.side} {self.quantity} @ {self.price})"


@dataclass(frozen=True, slots=True)
class OrderBookLevel:
    """Single level in order book (price + quantity)."""

    price: Price
    quantity: Quantity
    order_count: int = 1

    @classmethod
    def from_raw(
        cls,
        price: Decimal | float,
        quantity: Decimal | float,
        order_count: int = 1,
        currency: str = "USD",
    ) -> OrderBookLevel:
        return cls(
            price=Price(value=to_decimal(price), currency=currency),
            quantity=Quantity(value=to_decimal(quantity)),
            order_count=order_count,
        )

    def __str__(self) -> str:
        return f"{self.price} x {self.quantity} ({self.order_count} orders)"


@dataclass(frozen=True, slots=True)
class OrderBookSnapshot:
    """
    Order book snapshot with bids and asks.

    Immutable snapshot of market depth at a point in time.
    """

    symbol: SymbolId
    timestamp: datetime
    bids: tuple[OrderBookLevel, ...]  # Sorted descending (best bid first)
    asks: tuple[OrderBookLevel, ...]  # Sorted ascending (best ask first)
    exchange: str = "NASDAQ"
    sequence: Optional[int] = None

    def __post_init__(self) -> None:
        """Validate order book structure."""
        if not self.bids and not self.asks:
            raise ValueError("Order book must have at least one bid or ask")

        # Validate bid ordering (descending)
        for i in range(len(self.bids) - 1):
            if self.bids[i].price.value < self.bids[i + 1].price.value:
                raise ValueError("Bids must be sorted descending by price")

        # Validate ask ordering (ascending)
        for i in range(len(self.asks) - 1):
            if self.asks[i].price.value > self.asks[i + 1].price.value:
                raise ValueError("Asks must be sorted ascending by price")

        # Validate spread (best bid < best ask)
        if self.bids and self.asks:
            if self.bids[0].price.value >= self.asks[0].price.value:
                raise ValueError("Best bid must be less than best ask")

    @classmethod
    def from_raw(
        cls,
        symbol: str,
        timestamp: datetime,
        bids: list[tuple[Decimal | float, Decimal | float, int]],
        asks: list[tuple[Decimal | float, Decimal | float, int]],
        currency: str = "USD",
        exchange: str = "NASDAQ",
        sequence: int | None = None,
    ) -> OrderBookSnapshot:
        """Create OrderBookSnapshot from raw values."""
        bid_levels = tuple(
            OrderBookLevel.from_raw(price=p, quantity=q, order_count=c, currency=currency)
            for p, q, c in bids
        )
        ask_levels = tuple(
            OrderBookLevel.from_raw(price=p, quantity=q, order_count=c, currency=currency)
            for p, q, c in asks
        )
        return cls(
            symbol=SymbolId.from_symbol(symbol),
            timestamp=timestamp,
            bids=bid_levels,
            asks=ask_levels,
            exchange=exchange,
            sequence=sequence,
        )

    @property
    def best_bid(self) -> Optional[OrderBookLevel]:
        """Get best bid level."""
        return self.bids[0] if self.bids else None

    @property
    def best_ask(self) -> Optional[OrderBookLevel]:
        """Get best ask level."""
        return self.asks[0] if self.asks else None

    @property
    def spread(self) -> Optional[Price]:
        """Calculate bid-ask spread."""
        if self.best_bid and self.best_ask:
            return Price(
                value=self.best_ask.price.value - self.best_bid.price.value,
                currency=self.best_bid.price.currency,
            )
        return None

    @property
    def mid_price(self) -> Optional[Price]:
        """Calculate mid price."""
        if self.best_bid and self.best_ask:
            mid = (self.best_bid.price.value + self.best_ask.price.value) / 2
            return Price(value=mid, currency=self.best_bid.price.currency)
        return None

    @property
    def bid_depth(self) -> Quantity:
        """Total bid quantity."""
        return Quantity(value=sum(level.quantity.value for level in self.bids))

    @property
    def ask_depth(self) -> Quantity:
        """Total ask quantity."""
        return Quantity(value=sum(level.quantity.value for level in self.asks))

    def __str__(self) -> str:
        bid_str = f"Bid: {self.best_bid}" if self.best_bid else "Bid: None"
        ask_str = f"Ask: {self.best_ask}" if self.best_ask else "Ask: None"
        return f"OrderBook({self.symbol} @ {self.timestamp}: {bid_str}, {ask_str})"


@dataclass(frozen=True, slots=True)
class MarketSnapshot:
    """
    Complete market snapshot for a symbol.

    Combines latest bar, order book, and trade info.
    """

    symbol: SymbolId
    timestamp: datetime = field(default_factory=now_utc)
    latest_bar: Optional[Bar] = None
    order_book: Optional[OrderBookSnapshot] = None
    latest_trade: Optional[Tick] = None
    exchange: str = "NASDAQ"

    @property
    def current_price(self) -> Optional[Price]:
        """Get current best price estimate."""
        if self.latest_trade:
            return self.latest_trade.price
        if self.order_book and self.order_book.mid_price:
            return self.order_book.mid_price
        if self.latest_bar:
            return self.latest_bar.close_price
        return None

    def __str__(self) -> str:
        price = self.current_price
        return f"MarketSnapshot({self.symbol} @ {self.timestamp}: {price})"