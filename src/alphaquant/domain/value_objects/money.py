"""
AlphaQuant AI - Money Value Objects

Immutable value objects for monetary amounts, prices, and quantities
with built-in validation and arithmetic operations.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP
from typing import Self

from alphaquant.shared.kernel.constants import (
    PRICE_PRECISION,
    QUANTITY_PRECISION,
    PERCENTAGE_PRECISION,
    BASIS_POINT_PRECISION,
    MIN_PRICE,
    MAX_PRICE,
    MIN_QUANTITY,
    MAX_QUANTITY,
    DEFAULT_CURRENCY,
)
from alphaquant.shared.kernel.utils import (
    round_price,
    round_quantity,
    round_decimal,
    validate_price,
    validate_quantity,
    to_decimal,
)


@dataclass(frozen=True, slots=True)
class Money:
    """
    Immutable money value object with currency.

    Represents a monetary amount in a specific currency.
    Supports arithmetic operations with currency validation.
    """

    amount: Decimal
    currency: str = DEFAULT_CURRENCY

    def __post_init__(self) -> None:
        """Validate and normalize after initialization."""
        object.__setattr__(self, "amount", to_decimal(self.amount))
        object.__setattr__(self, "currency", self.currency.upper())

        if self.amount.is_nan() or self.amount.is_infinite():
            raise ValueError("Amount cannot be NaN or infinite")

    @classmethod
    def zero(cls, currency: str = DEFAULT_CURRENCY) -> Self:
        """Create zero money amount."""
        return cls(amount=Decimal("0"), currency=currency)

    @classmethod
    def from_cents(cls, cents: int, currency: str = DEFAULT_CURRENCY) -> Self:
        """Create money from integer cents."""
        return cls(amount=Decimal(cents) / Decimal("100"), currency=currency)

    def __add__(self, other: Self) -> Self:
        if not isinstance(other, Money):
            return NotImplemented
        if self.currency != other.currency:
            raise ValueError(f"Cannot add {self.currency} and {other.currency}")
        return Money(amount=self.amount + other.amount, currency=self.currency)

    def __sub__(self, other: Self) -> Self:
        if not isinstance(other, Money):
            return NotImplemented
        if self.currency != other.currency:
            raise ValueError(f"Cannot subtract {other.currency} from {self.currency}")
        return Money(amount=self.amount - other.amount, currency=self.currency)

    def __mul__(self, factor: Decimal | float | int) -> Self:
        if isinstance(factor, (float, int)):
            factor = Decimal(str(factor))
        return Money(amount=self.amount * factor, currency=self.currency)

    def __truediv__(self, divisor: Decimal | float | int) -> Self:
        if isinstance(divisor, (float, int)):
            divisor = Decimal(str(divisor))
        if divisor == 0:
            raise ZeroDivisionError("Cannot divide by zero")
        return Money(amount=self.amount / divisor, currency=self.currency)

    def __neg__(self) -> Self:
        return Money(amount=-self.amount, currency=self.currency)

    def __abs__(self) -> Self:
        return Money(amount=abs(self.amount), currency=self.currency)

    def __lt__(self, other: Self) -> bool:
        if not isinstance(other, Money):
            return NotImplemented
        if self.currency != other.currency:
            raise ValueError(f"Cannot compare {self.currency} and {other.currency}")
        return self.amount < other.amount

    def __le__(self, other: Self) -> bool:
        return self < other or self == other

    def __gt__(self, other: Self) -> bool:
        return not self <= other

    def __ge__(self, other: Self) -> bool:
        return not self < other

    def is_zero(self) -> bool:
        """Check if amount is zero."""
        return self.amount == 0

    def is_positive(self) -> bool:
        """Check if amount is positive."""
        return self.amount > 0

    def is_negative(self) -> bool:
        """Check if amount is negative."""
        return self.amount < 0

    def to_cents(self) -> int:
        """Convert to integer cents."""
        return int((self.amount * Decimal("100")).quantize(Decimal("1"), rounding=ROUND_HALF_UP))

    def __str__(self) -> str:
        return f"{self.amount:.{PRICE_PRECISION}f} {self.currency}"

    def __repr__(self) -> str:
        return f"Money(amount={self.amount}, currency='{self.currency}')"


@dataclass(frozen=True, slots=True)
class Price:
    """
    Immutable price value object with validation.

    Ensures price is within valid range and proper precision.
    """

    value: Decimal
    currency: str = DEFAULT_CURRENCY
    timestamp: str | None = None  # ISO format timestamp
    source: str | None = None

    def __post_init__(self) -> None:
        """Validate and normalize price."""
        value = validate_price(self.value)
        object.__setattr__(self, "value", value)
        object.__setattr__(self, "currency", self.currency.upper())

        if self.timestamp is not None and not isinstance(self.timestamp, str):
            raise ValueError("Timestamp must be ISO format string")

    @classmethod
    def from_float(cls, value: float, currency: str = DEFAULT_CURRENCY) -> Self:
        """Create price from float."""
        return cls(value=Decimal(str(value)), currency=currency)

    def __float__(self) -> float:
        return float(self.value)

    def __str__(self) -> str:
        return f"{self.value:.{PRICE_PRECISION}f} {self.currency}"

    def __repr__(self) -> str:
        return f"Price(value={self.value}, currency='{self.currency}')"

    # Comparison operators
    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Price):
            return NotImplemented
        return self.value == other.value and self.currency == other.currency

    def __lt__(self, other: Self) -> bool:
        if not isinstance(other, Price):
            return NotImplemented
        if self.currency != other.currency:
            raise ValueError(f"Cannot compare prices in different currencies")
        return self.value < other.value

    def __le__(self, other: Self) -> bool:
        return self < other or self == other

    def __gt__(self, other: Self) -> bool:
        return not self <= other

    def __ge__(self, other: Self) -> bool:
        return not self < other

    # Arithmetic with quantities
    def __mul__(self, quantity: Quantity) -> Money:
        """Multiply price by quantity to get money value."""
        if not isinstance(quantity, Quantity):
            return NotImplemented
        return Money(amount=self.value * quantity.value, currency=self.currency)


@dataclass(frozen=True, slots=True)
class Quantity:
    """
    Immutable quantity value object with validation.

    Represents a quantity of shares, contracts, or units.
    """

    value: Decimal
    unit: str = "shares"

    def __post_init__(self) -> None:
        """Validate and normalize quantity."""
        value = validate_quantity(self.value)
        object.__setattr__(self, "value", value)

        if not self.unit or not isinstance(self.unit, str):
            raise ValueError("Unit must be a non-empty string")

    @classmethod
    def from_float(cls, value: float, unit: str = "shares") -> Self:
        """Create quantity from float."""
        return cls(value=Decimal(str(value)), unit=unit)

    @classmethod
    def from_int(cls, value: int, unit: str = "shares") -> Self:
        """Create quantity from integer."""
        return cls(value=Decimal(value), unit=unit)

    def __float__(self) -> float:
        return float(self.value)

    def __int__(self) -> int:
        return int(self.value)

    def __str__(self) -> str:
        return f"{self.value:.{QUANTITY_PRECISION}f} {self.unit}"

    def __repr__(self) -> str:
        return f"Quantity(value={self.value}, unit='{self.unit}')"

    # Comparison operators
    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Quantity):
            return NotImplemented
        return self.value == other.value and self.unit == other.unit

    def __lt__(self, other: Self) -> bool:
        if not isinstance(other, Quantity):
            return NotImplemented
        if self.unit != other.unit:
            raise ValueError(f"Cannot compare quantities with different units")
        return self.value < other.value

    def __le__(self, other: Self) -> bool:
        return self < other or self == other

    def __gt__(self, other: Self) -> bool:
        return not self <= other

    def __ge__(self, other: Self) -> bool:
        return not self < other

    # Arithmetic operators
    def __add__(self, other: Self) -> Self:
        if not isinstance(other, Quantity):
            return NotImplemented
        if self.unit != other.unit:
            raise ValueError(f"Cannot add quantities with different units")
        return Quantity(value=self.value + other.value, unit=self.unit)

    def __sub__(self, other: Self) -> Self:
        if not isinstance(other, Quantity):
            return NotImplemented
        if self.unit != other.unit:
            raise ValueError(f"Cannot subtract quantities with different units")
        return Quantity(value=self.value - other.value, unit=self.unit)

    def __mul__(self, factor: Decimal | float | int) -> Self:
        if isinstance(factor, (float, int)):
            factor = Decimal(str(factor))
        return Quantity(value=self.value * factor, unit=self.unit)

    def __truediv__(self, divisor: Decimal | float | int) -> Self:
        if isinstance(divisor, (float, int)):
            divisor = Decimal(str(divisor))
        if divisor == 0:
            raise ZeroDivisionError("Cannot divide by zero")
        return Quantity(value=self.value / divisor, unit=self.unit)

    def is_zero(self) -> bool:
        """Check if quantity is zero."""
        return self.value == 0

    def is_positive(self) -> bool:
        """Check if quantity is positive."""
        return self.value > 0