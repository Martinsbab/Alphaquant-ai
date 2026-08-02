"""
AlphaQuant AI - Trading Enums and Value Objects

Enumerations and value objects for trading domain concepts.
"""

from __future__ import annotations

from enum import Enum, auto
from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from typing import Optional

from alphaquant.domain.value_objects.money import Money, Price, Quantity
from alphaquant.domain.value_objects.percentage import Percentage, BasisPoints
from alphaquant.domain.value_objects.identifiers import SymbolId, PortfolioId, StrategyId


class OrderSide(str, Enum):
    """Order side enumeration."""

    BUY = "buy"
    SELL = "sell"

    @property
    def multiplier(self) -> int:
        """Return +1 for buy, -1 for sell."""
        return 1 if self == OrderSide.BUY else -1

    @property
    def opposite(self) -> OrderSide:
        """Return opposite side."""
        return OrderSide.SELL if self == OrderSide.BUY else OrderSide.BUY

    def __str__(self) -> str:
        return self.value


class OrderType(str, Enum):
    """Order type enumeration."""

    MARKET = "market"
    LIMIT = "limit"
    STOP = "stop"
    STOP_LIMIT = "stop_limit"
    TRAILING_STOP = "trailing_stop"
    ICEBERG = "iceberg"
    TWAP = "twap"
    VWAP = "vwap"
    POV = "pov"  # Percentage of Volume


class OrderStatus(str, Enum):
    """Order status enumeration."""

    PENDING = "pending"
    SUBMITTED = "submitted"
    PARTIAL = "partial"
    FILLED = "filled"
    CANCELLED = "cancelled"
    REJECTED = "rejected"
    EXPIRED = "expired"

    @property
    def is_active(self) -> bool:
        """Check if order is still active."""
        return self in (OrderStatus.PENDING, OrderStatus.SUBMITTED, OrderStatus.PARTIAL)

    @property
    def is_terminal(self) -> bool:
        """Check if order is in terminal state."""
        return self in (OrderStatus.FILLED, OrderStatus.CANCELLED, OrderStatus.REJECTED, OrderStatus.EXPIRED)

    @property
    def is_filled(self) -> bool:
        """Check if order is completely filled."""
        return self == OrderStatus.FILLED


class TimeInForce(str, Enum):
    """Time in force enumeration."""

    DAY = "day"
    GTC = "gtc"  # Good Till Cancelled
    IOC = "ioc"  # Immediate Or Cancel
    FOK = "fok"  # Fill Or Kill
    GTD = "gtd"  # Good Till Date
    OPG = "opg"  # At The Opening
    CLO = "clo"  # At The Close


class PositionSide(str, Enum):
    """Position side enumeration."""

    LONG = "long"
    SHORT = "short"
    FLAT = "flat"

    @property
    def multiplier(self) -> int:
        """Return +1 for long, -1 for short, 0 for flat."""
        if self == PositionSide.LONG:
            return 1
        elif self == PositionSide.SHORT:
            return -1
        return 0

    @property
    def opposite(self) -> PositionSide:
        """Return opposite side."""
        if self == PositionSide.LONG:
            return PositionSide.SHORT
        elif self == PositionSide.SHORT:
            return PositionSide.LONG
        return PositionSide.FLAT

    def __str__(self) -> str:
        return self.value


class SignalDirection(str, Enum):
    """Signal direction enumeration."""

    LONG = "long"
    SHORT = "short"
    FLAT = "flat"
    CLOSE_LONG = "close_long"
    CLOSE_SHORT = "close_short"

    @property
    def multiplier(self) -> int:
        if self in (SignalDirection.LONG, SignalDirection.CLOSE_SHORT):
            return 1
        elif self in (SignalDirection.SHORT, SignalDirection.CLOSE_LONG):
            return -1
        return 0

    @property
    def is_entry(self) -> bool:
        return self in (SignalDirection.LONG, SignalDirection.SHORT)

    @property
    def is_exit(self) -> bool:
        return self in (SignalDirection.CLOSE_LONG, SignalDirection.CLOSE_SHORT, SignalDirection.FLAT)


class SignalStrength(str, Enum):
    """Signal strength enumeration."""

    WEAK = "weak"
    MODERATE = "moderate"
    STRONG = "strong"
    VERY_STRONG = "very_strong"

    @property
    def weight(self) -> float:
        weights = {
            SignalStrength.WEAK: 0.25,
            SignalStrength.MODERATE: 0.5,
            SignalStrength.STRONG: 0.75,
            SignalStrength.VERY_STRONG: 1.0,
        }
        return weights[self]


class SignalType(str, Enum):
    """Signal type classification."""

    MOMENTUM = "momentum"
    MEAN_REVERSION = "mean_reversion"
    BREAKOUT = "breakout"
    TREND_FOLLOWING = "trend_following"
    STATISTICAL_ARBITRAGE = "statistical_arbitrage"
    FACTOR = "factor"
    MACHINE_LEARNING = "machine_learning"
    MANUAL = "manual"
    CUSTOM = "custom"


class AssetClass(str, Enum):
    """Asset class enumeration."""

    EQUITY = "equity"
    FIXED_INCOME = "fixed_income"
    COMMODITY = "commodity"
    CURRENCY = "currency"
    CRYPTO = "crypto"
    DERIVATIVE = "derivative"
    ETF = "etf"
    MUTUAL_FUND = "mutual_fund"
    REIT = "reit"
    ALTERNATIVE = "alternative"


class Exchange(str, Enum):
    """Exchange enumeration."""

    NASDAQ = "NASDAQ"
    NYSE = "NYSE"
    AMEX = "AMEX"
    ARCA = "ARCA"
    BATS = "BATS"
    IEX = "IEX"
    CBOE = "CBOE"
    CME = "CME"
    ICE = "ICE"
    LSE = "LSE"
    TSE = "TSE"
    HKEX = "HKEX"
    ASX = "ASX"
    BINANCE = "BINANCE"
    COINBASE = "COINBASE"
    KRAKEN = "KRAKEN"
    BYBIT = "BYBIT"
    OKX = "OKX"
    CUSTOM = "CUSTOM"


class Currency(str, Enum):
    """Currency enumeration (ISO 4217)."""

    USD = "USD"
    EUR = "EUR"
    GBP = "GBP"
    JPY = "JPY"
    CHF = "CHF"
    CAD = "CAD"
    AUD = "AUD"
    NZD = "NZD"
    CNY = "CNY"
    HKD = "HKD"
    SGD = "SGD"
    BTC = "BTC"
    ETH = "ETH"


# --- Trading Value Objects ---


@dataclass(frozen=True, slots=True)
class OrderInstruction:
    """
    Immutable order instruction value object.

    Contains all information needed to place an order.
    """

    symbol: SymbolId
    side: OrderSide
    order_type: OrderType
    quantity: Quantity
    price: Optional[Price] = None
    stop_price: Optional[Price] = None
    trailing_amount: Optional[Price] = None
    time_in_force: TimeInForce = TimeInForce.DAY
    expires_at: Optional[datetime] = None
    portfolio_id: Optional[PortfolioId] = None
    strategy_id: Optional[StrategyId] = None
    client_order_id: Optional[str] = None
    metadata: dict = field(default_factory=dict)

    def __post_init__(self) -> None:
        """Validate order instruction."""
        if self.order_type in (OrderType.LIMIT, OrderType.STOP_LIMIT) and self.price is None:
            raise ValueError(f"Limit price required for {self.order_type.value} order")
        if self.order_type in (OrderType.STOP, OrderType.STOP_LIMIT) and self.stop_price is None:
            raise ValueError(f"Stop price required for {self.order_type.value} order")
        if self.order_type == OrderType.TRAILING_STOP and self.trailing_amount is None:
            raise ValueError("Trailing amount required for trailing stop order")
        if self.time_in_force == TimeInForce.GTD and self.expires_at is None:
            raise ValueError("Expiration time required for GTD orders")
        if self.quantity.value <= 0:
            raise ValueError("Quantity must be positive")

    @classmethod
    def market_order(
        cls,
        symbol: SymbolId,
        side: OrderSide,
        quantity: Quantity,
        **kwargs,
    ) -> OrderInstruction:
        """Create market order instruction."""
        return cls(
            symbol=symbol,
            side=side,
            order_type=OrderType.MARKET,
            quantity=quantity,
            **kwargs,
        )

    @classmethod
    def limit_order(
        cls,
        symbol: SymbolId,
        side: OrderSide,
        quantity: Quantity,
        price: Price,
        **kwargs,
    ) -> OrderInstruction:
        """Create limit order instruction."""
        return cls(
            symbol=symbol,
            side=side,
            order_type=OrderType.LIMIT,
            quantity=quantity,
            price=price,
            **kwargs,
        )

    @classmethod
    def stop_order(
        cls,
        symbol: SymbolId,
        side: OrderSide,
        quantity: Quantity,
        stop_price: Price,
        **kwargs,
    ) -> OrderInstruction:
        """Create stop order instruction."""
        return cls(
            symbol=symbol,
            side=side,
            order_type=OrderType.STOP,
            quantity=quantity,
            stop_price=stop_price,
            **kwargs,
        )


@dataclass(frozen=True, slots=True)
class Fill:
    """
    Immutable fill/execution record.

    Represents a partial or complete order fill.
    """

    order_id: str
    fill_id: str
    symbol: SymbolId
    side: OrderSide
    quantity: Quantity
    price: Price
    commission: Money
    timestamp: datetime
    exchange: str = "NASDAQ"
    liquidity_indicator: Optional[str] = None  # "maker" or "taker"
    metadata: dict = field(default_factory=dict)

    @property
    def notional(self) -> Money:
        """Calculate fill notional value."""
        return self.price * self.quantity


@dataclass(frozen=True, slots=True)
class Commission:
    """
    Commission calculation result.

    Breaks down commission into components.
    """

    total: Money
    per_share: Money
    per_contract: Money
    percentage: Money
    minimum: Money
    maximum: Money
    breakdown: dict = field(default_factory=dict)

    def __str__(self) -> str:
        return f"Commission(total={self.total})"


@dataclass(frozen=True, slots=True)
class Slippage:
    """
    Slippage estimation result.

    Breaks down slippage into components.
    """

    estimated: Money
    market_impact: Money
    timing: Money
    spread_cost: Money
    breakdown: dict = field(default_factory=dict)

    def __str__(self) -> str:
        return f"Slippage(estimated={self.estimated})"