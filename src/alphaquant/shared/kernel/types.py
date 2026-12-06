"""
AlphaQuant AI - Shared Kernel Types

Strongly-typed value objects and identifiers for the domain.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import NewType

from pydantic import BaseModel, Field, field_validator


# --- Constants used by validators ---
MIN_PRICE = Decimal("0.000001")
MAX_PRICE = Decimal("1000000")
MIN_QUANTITY = Decimal("0")
MAX_QUANTITY = Decimal("1000000000")
PRICE_PRECISION = 8
QUANTITY_PRECISION = 8


def now_utc() -> datetime:
    """Get current UTC timestamp."""
    return datetime.now().astimezone()


# --- Identifier Types ---

EntityId = NewType("EntityId", uuid.UUID)
Symbol = NewType("Symbol", str)
Price = NewType("Price", Decimal)
Quantity = NewType("Quantity", Decimal)
Timestamp = NewType("Timestamp", datetime)
Currency = NewType("Currency", str)
Exchange = NewType("Exchange", str)
OrderId = NewType("OrderId", uuid.UUID)
TradeId = NewType("TradeId", uuid.UUID)
PortfolioId = NewType("PortfolioId", uuid.UUID)
StrategyId = NewType("StrategyId", uuid.UUID)
SignalId = NewType("SignalId", uuid.UUID)
RiskLimitId = NewType("RiskLimitId", uuid.UUID)
CorrelationId = NewType("CorrelationId", uuid.UUID)


# --- Value Objects ---

@dataclass(frozen=True, slots=True)
class Money(BaseModel):
    """Immutable money value object with currency."""

    amount: Decimal = Field(..., description="Monetary amount")
    currency: Currency = Field(default=Currency("USD"), description="ISO 4217 currency code")

    @field_validator("amount", mode="before")
    @classmethod
    def _validate_amount(cls, v: Decimal | float | str) -> Decimal:
        if isinstance(v, (float, str)):
            return Decimal(str(v))
        return v

    @field_validator("currency", mode="before")
    @classmethod
    def _validate_currency(cls, v: str) -> Currency:
        return Currency(v.upper())

    def __add__(self, other: Money) -> Money:
        if not isinstance(other, Money):
            return NotImplemented
        if self.currency != other.currency:
            raise ValueError(f"Cannot add {self.currency} and {other.currency}")
        return Money(amount=self.amount + other.amount, currency=self.currency)

    def __sub__(self, other: Money) -> Money:
        if not isinstance(other, Money):
            return NotImplemented
        if self.currency != other.currency:
            raise ValueError(f"Cannot subtract {other.currency} from {self.currency}")
        return Money(amount=self.amount - other.amount, currency=self.currency)

    def __mul__(self, factor: Decimal | float | int) -> Money:
        if isinstance(factor, (float, int)):
            factor = Decimal(str(factor))
        return Money(amount=self.amount * factor, currency=self.currency)

    def __truediv__(self, divisor: Decimal | float | int) -> Money:
        if isinstance(divisor, (float, int)):
            divisor = Decimal(str(divisor))
        if divisor == 0:
            raise ZeroDivisionError("Cannot divide by zero")
        return Money(amount=self.amount / divisor, currency=self.currency)

    def __neg__(self) -> Money:
        return Money(amount=-self.amount, currency=self.currency)

    def __abs__(self) -> Money:
        return Money(amount=abs(self.amount), currency=self.currency)

    def __lt__(self, other: Money) -> bool:
        if not isinstance(other, Money):
            return NotImplemented
        if self.currency != other.currency:
            raise ValueError(f"Cannot compare {self.currency} and {other.currency}")
        return self.amount < other.amount

    def __le__(self, other: Money) -> bool:
        return self < other or self == other

    def __gt__(self, other: Money) -> bool:
        return not self <= other

    def __ge__(self, other: Money) -> bool:
        return not self < other

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Money):
            return NotImplemented
        return self.amount == other.amount and self.currency == other.currency

    def __hash__(self) -> int:
        return hash((self.amount, self.currency))

    def __str__(self) -> str:
        return f"{self.amount:.{PRICE_PRECISION}f} {self.currency}"

    def __repr__(self) -> str:
        return f"Money(amount={self.amount}, currency='{self.currency}')"


@dataclass(frozen=True, slots=True)
class PriceValue(BaseModel):
    """Immutable price value object with validation."""

    value: Decimal = Field(..., ge=MIN_PRICE, le=MAX_PRICE, description="Price value")
    currency: Currency = Field(default=Currency("USD"), description="Price currency")
    timestamp: Timestamp = Field(default_factory=now_utc, description="Price timestamp")
    source: str | None = Field(default=None, description="Price source")

    @field_validator("value", mode="before")
    @classmethod
    def _validate_value(cls, v: Decimal | float | str) -> Decimal:
        if isinstance(v, (float, str)):
            return Decimal(str(v))
        return v

    def __float__(self) -> float:
        return float(self.value)

    def __str__(self) -> str:
        return f"{self.value:.{PRICE_PRECISION}f} {self.currency}"

    def __repr__(self) -> str:
        return f"PriceValue(value={self.value}, currency='{self.currency}', timestamp={self.timestamp})"


@dataclass(frozen=True, slots=True)
class QuantityValue(BaseModel):
    """Immutable quantity value object with validation."""

    value: Decimal = Field(..., ge=MIN_QUANTITY, le=MAX_QUANTITY, description="Quantity value")
    unit: str = Field(default="shares", description="Unit of measure")

    @field_validator("value", mode="before")
    @classmethod
    def _validate_value(cls, v: Decimal | float | str) -> Decimal:
        if isinstance(v, (float, str)):
            return Decimal(str(v))
        return v

    def __float__(self) -> float:
        return float(self.value)

    def __str__(self) -> str:
        return f"{self.value:.{QUANTITY_PRECISION}f} {self.unit}"

    def __repr__(self) -> str:
        return f"QuantityValue(value={self.value}, unit='{self.unit}')"


@dataclass(frozen=True, slots=True)
class Percentage(BaseModel):
    """Immutable percentage value object."""

    value: Decimal = Field(..., ge=Decimal("-1"), le=Decimal("1"), description="Percentage as decimal (0.01 = 1%)")

    @field_validator("value", mode="before")
    @classmethod
    def _validate_value(cls, v: Decimal | float | str) -> Decimal:
        if isinstance(v, (float, str)):
            return Decimal(str(v))
        return v

    @classmethod
    def from_basis_points(cls, bps: int) -> Percentage:
        """Create percentage from basis points."""
        return cls(value=Decimal(bps) / Decimal("10000"))

    @classmethod
    def from_percent(cls, percent: float | Decimal | str) -> Percentage:
        """Create percentage from percent value (1.0 = 1%)."""
        return cls(value=Decimal(str(percent)) / Decimal("100"))

    def to_basis_points(self) -> int:
        """Convert to basis points."""
        return int(self.value * Decimal("10000"))

    def to_percent(self) -> Decimal:
        """Convert to percent (1.0 = 1%)."""
        return self.value * Decimal("100")

    def __float__(self) -> float:
        return float(self.value)

    def __str__(self) -> str:
        return f"{self.to_percent():.2f}%"

    def __repr__(self) -> str:
        return f"Percentage(value={self.value})"

    def __mul__(self, other: Decimal | float | int) -> Decimal:
        if isinstance(other, (float, int)):
            other = Decimal(str(other))
        return self.value * other

    def __rmul__(self, other: Decimal | float | int) -> Decimal:
        return self.__mul__(other)


# --- Enums ---

from enum import Enum, auto


class OrderSide(Enum):
    """Order side enumeration."""
    BUY = auto()
    SELL = auto()

    def __str__(self) -> str:
        return self.name.lower()

    @property
    def is_buy(self) -> bool:
        return self == OrderSide.BUY

    @property
    def is_sell(self) -> bool:
        return self == OrderSide.SELL

    @property
    def multiplier(self) -> int:
        return 1 if self == OrderSide.BUY else -1


class OrderType(Enum):
    """Order type enumeration."""
    MARKET = auto()
    LIMIT = auto()
    STOP = auto()
    STOP_LIMIT = auto()
    TRAILING_STOP = auto()
    ICEBERG = auto()
    TWAP = auto()
    VWAP = auto()
    POV = auto()


class OrderStatus(Enum):
    """Order status enumeration."""
    PENDING = auto()
    SUBMITTED = auto()
    PARTIALLY_FILLED = auto()
    FILLED = auto()
    CANCELLED = auto()
    REJECTED = auto()
    EXPIRED = auto()

    @property
    def is_active(self) -> bool:
        return self in (OrderStatus.PENDING, OrderStatus.SUBMITTED, OrderStatus.PARTIALLY_FILLED)

    @property
    def is_terminal(self) -> bool:
        return self in (OrderStatus.FILLED, OrderStatus.CANCELLED, OrderStatus.REJECTED, OrderStatus.EXPIRED)

    @property
    def is_filled(self) -> bool:
        return self == OrderStatus.FILLED


class TimeInForce(Enum):
    """Time in force enumeration."""
    DAY = auto()
    GTC = auto()  # Good Till Cancelled
    IOC = auto()  # Immediate Or Cancel
    FOK = auto()  # Fill Or Kill
    GTD = auto()  # Good Till Date
    OPG = auto()  # At The Opening
    CLO = auto()  # At The Close


class AssetClass(Enum):
    """Asset class enumeration."""
    EQUITY = auto()
    FIXED_INCOME = auto()
    COMMODITY = auto()
    CURRENTCY = auto()
    CRYPTO = auto()
    DERIVATIVE = auto()
    ETF = auto()
    MUTUAL_FUND = auto()
    REIT = auto()
    ALTERNATIVE = auto()


class MarketDataType(Enum):
    """Market data type enumeration."""
    TRADE = auto()
    QUOTE = auto()
    BAR = auto()
    ORDER_BOOK = auto()
    MARKET_DEPTH = auto()
    FUNDAMENTAL = auto()
    ALTERNATIVE = auto()


class SignalDirection(Enum):
    """Signal direction enumeration."""
    LONG = auto()
    SHORT = auto()
    FLAT = auto()

    @property
    def multiplier(self) -> int:
        if self == SignalDirection.LONG:
            return 1
        elif self == SignalDirection.SHORT:
            return -1
        return 0


class SignalType(str, Enum):
    """Signal action type (BUY, SELL, HOLD)."""
    BUY = "BUY"
    SELL = "SELL"
    HOLD = "HOLD"
    LONG = "BUY"
    SHORT = "SELL"
    FLAT = "HOLD"


class SignalStrength(Enum):
    """Signal strength enumeration."""
    WEAK = auto()
    MODERATE = auto()
    STRONG = auto()
    VERY_STRONG = auto()

    @property
    def weight(self) -> float:
        weights = {
            SignalStrength.WEAK: 0.25,
            SignalStrength.MODERATE: 0.5,
            SignalStrength.STRONG: 0.75,
            SignalStrength.VERY_STRONG: 1.0,
        }
        return weights[self]


class OptimizationMethod(Enum):
    """Portfolio optimization method enumeration."""
    MEAN_VARIANCE = auto()
    MINIMUM_VARIANCE = auto()
    MAXIMUM_SHARPE = auto()
    RISK_PARITY = auto()
    HRP = auto()  # Hierarchical Risk Parity
    EQUAL_WEIGHT = auto()
    INVERSE_VOLATILITY = auto()
    INVERSE_CORRELATION = auto()
    MAXIMUM_DIVERSIFICATION = auto()
    BLACK_LITTERMAN = auto()
    CLA = auto()  # Critical Line Algorithm
    MVO = auto()  # Mean-Variance Optimization


class RiskModel(Enum):
    """Risk model enumeration."""
    SAMPLE_COVARIANCE = auto()
    LEDOIT_WOLF = auto()
    ORACLE_APPROXIMATING = auto()
    FACTOR_MODEL = auto()
    SHRINKAGE = auto()
    CONSTANT_CORRELATION = auto()
    SINGLE_FACTOR = auto()
    MULTI_FACTOR = auto()
    GARCH = auto()
    EWMA = auto()


class CostModel(Enum):
    """Transaction cost model enumeration."""
    FIXED = auto()
    LINEAR = auto()
    QUADRATIC = auto()
    SQUARE_ROOT = auto()
    ALMIGHTY = auto()
    MARTIN = auto()


__all__ = [
    # Identifier Types
    "EntityId",
    "Symbol",
    "Price",
    "Quantity",
    "Timestamp",
    "Currency",
    "Exchange",
    "OrderId",
    "TradeId",
    "PortfolioId",
    "StrategyId",
    "SignalId",
    "RiskLimitId",
    "CorrelationId",
    # Value Objects
    "Money",
    "PriceValue",
    "QuantityValue",
    "Percentage",
    # Enums
    "OrderSide",
    "OrderType",
    "OrderStatus",
    "TimeInForce",
    "AssetClass",
    "MarketDataType",
    "SignalDirection",
    "SignalType",
    "SignalStrength",
    "OptimizationMethod",
    "RiskModel",
    "CostModel",
]