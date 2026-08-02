"""
AlphaQuant AI - Percentage Value Objects

Immutable value objects for percentages, basis points, and ratios
with built-in conversion and arithmetic operations.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP
from typing import Self

from alphaquant.shared.kernel.constants import (
    PERCENTAGE_PRECISION,
    BASIS_POINT_PRECISION,
)
from alphaquant.shared.kernel.utils import (
    round_percentage,
    round_basis_points,
    to_decimal,
    bps_to_decimal,
    decimal_to_bps,
    pct_to_decimal,
    decimal_to_pct,
)


@dataclass(frozen=True, slots=True)
class Percentage:
    """
    Immutable percentage value object.

    Stores percentage as a decimal (0.01 = 1%).
    Provides conversions to/from basis points and decimal form.
    """

    value: Decimal  # Stored as decimal (0.01 = 1%)

    def __post_init__(self) -> None:
        """Validate and normalize percentage."""
        value = to_decimal(self.value)
        value = round_percentage(value)
        object.__setattr__(self, "value", value)

        # Allow negative percentages for losses/returns
        if value < Decimal("-1") or value > Decimal("10"):  # -100% to 1000%
            raise ValueError(f"Percentage {value} out of reasonable range (-1 to 10)")

    @classmethod
    def from_percent(cls, percent: Decimal | float | int | str) -> Self:
        """Create percentage from percent value (1.0 = 1%)."""
        return cls(value=pct_to_decimal(percent))

    @classmethod
    def from_basis_points(cls, bps: int | Decimal | float) -> Self:
        """Create percentage from basis points."""
        return cls(value=bps_to_decimal(bps))

    @classmethod
    def from_decimal(cls, decimal: Decimal | float | int | str) -> Self:
        """Create percentage from decimal (0.01 = 1%)."""
        return cls(value=to_decimal(decimal))

    @classmethod
    def zero(cls) -> Self:
        """Create zero percentage."""
        return cls(value=Decimal("0"))

    @classmethod
    def one_hundred_percent(cls) -> Self:
        """Create 100% percentage."""
        return cls(value=Decimal("1"))

    def to_percent(self) -> Decimal:
        """Convert to percent (1.0 = 1%)."""
        return decimal_to_pct(self.value)

    def to_basis_points(self) -> int:
        """Convert to basis points."""
        return int(decimal_to_bps(self.value))

    def to_decimal(self) -> Decimal:
        """Get raw decimal value."""
        return self.value

    def __float__(self) -> float:
        return float(self.value)

    def __str__(self) -> str:
        return f"{self.to_percent():.2f}%"

    def __repr__(self) -> str:
        return f"Percentage(value={self.value})"

    # Comparison operators
    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Percentage):
            return NotImplemented
        return self.value == other.value

    def __lt__(self, other: Self) -> bool:
        if not isinstance(other, Percentage):
            return NotImplemented
        return self.value < other.value

    def __le__(self, other: Self) -> bool:
        return self < other or self == other

    def __gt__(self, other: Self) -> bool:
        return not self <= other

    def __ge__(self, other: Self) -> bool:
        return not self < other

    # Arithmetic operators
    def __add__(self, other: Self) -> Self:
        if not isinstance(other, Percentage):
            return NotImplemented
        return Percentage(value=self.value + other.value)

    def __sub__(self, other: Self) -> Self:
        if not isinstance(other, Percentage):
            return NotImplemented
        return Percentage(value=self.value - other.value)

    def __mul__(self, factor: Decimal | float | int) -> Self:
        if isinstance(factor, (float, int)):
            factor = Decimal(str(factor))
        return Percentage(value=self.value * factor)

    def __rmul__(self, factor: Decimal | float | int) -> Self:
        return self.__mul__(factor)

    def __truediv__(self, divisor: Decimal | float | int) -> Self:
        if isinstance(divisor, (float, int)):
            divisor = Decimal(str(divisor))
        if divisor == 0:
            raise ZeroDivisionError("Cannot divide by zero")
        return Percentage(value=self.value / divisor)

    def __neg__(self) -> Self:
        return Percentage(value=-self.value)

    def __abs__(self) -> Self:
        return Percentage(value=abs(self.value))

    def is_zero(self) -> bool:
        return self.value == 0

    def is_positive(self) -> bool:
        return self.value > 0

    def is_negative(self) -> bool:
        return self.value < 0


@dataclass(frozen=True, slots=True)
class BasisPoints:
    """
    Immutable basis points value object.

    1 basis point = 0.01% = 0.0001 in decimal.
    Used for precise financial calculations (spreads, fees, etc.).
    """

    value: int  # Stored as integer basis points

    def __post_init__(self) -> None:
        """Validate basis points."""
        if not isinstance(self.value, int):
            try:
                object.__setattr__(self, "value", int(self.value))
            except (ValueError, TypeError):
                raise ValueError(f"Basis points must be integer, got {type(self.value)}")

        # Reasonable range: -10000 to 1000000 bps (-100% to 10000%)
        if self.value < -10000 or self.value > 1000000:
            raise ValueError(f"Basis points {self.value} out of reasonable range")

    @classmethod
    def from_decimal(cls, decimal: Decimal | float | int | str) -> Self:
        """Create from decimal (0.0001 = 1 bp)."""
        return cls(value=int(decimal_to_bps(to_decimal(decimal))))

    @classmethod
    def from_percent(cls, percent: Decimal | float | int | str) -> Self:
        """Create from percent (1% = 100 bps)."""
        decimal = pct_to_decimal(percent)
        return cls(value=int(decimal_to_bps(decimal)))

    @classmethod
    def from_percentage(cls, percentage: Percentage) -> Self:
        """Create from Percentage object."""
        return cls(value=percentage.to_basis_points())

    @classmethod
    def zero(cls) -> Self:
        """Create zero basis points."""
        return cls(value=0)

    def to_decimal(self) -> Decimal:
        """Convert to decimal."""
        return bps_to_decimal(self.value)

    def to_percentage(self) -> Percentage:
        """Convert to Percentage object."""
        return Percentage.from_basis_points(self.value)

    def to_percent(self) -> Decimal:
        """Convert to percent (100 bps = 1%)."""
        return self.to_decimal() * Decimal("100")

    def __float__(self) -> float:
        return float(self.to_decimal())

    def __int__(self) -> int:
        return self.value

    def __str__(self) -> str:
        return f"{self.value} bps"

    def __repr__(self) -> str:
        return f"BasisPoints(value={self.value})"

    # Comparison operators
    def __eq__(self, other: object) -> bool:
        if not isinstance(other, BasisPoints):
            return NotImplemented
        return self.value == other.value

    def __lt__(self, other: Self) -> bool:
        if not isinstance(other, BasisPoints):
            return NotImplemented
        return self.value < other.value

    def __le__(self, other: Self) -> bool:
        return self < other or self == other

    def __gt__(self, other: Self) -> bool:
        return not self <= other

    def __ge__(self, other: Self) -> bool:
        return not self < other

    # Arithmetic operators
    def __add__(self, other: Self) -> Self:
        if not isinstance(other, BasisPoints):
            return NotImplemented
        return BasisPoints(value=self.value + other.value)

    def __sub__(self, other: Self) -> Self:
        if not isinstance(other, BasisPoints):
            return NotImplemented
        return BasisPoints(value=self.value - other.value)

    def __mul__(self, factor: int) -> Self:
        if not isinstance(factor, int):
            return NotImplemented
        return BasisPoints(value=self.value * factor)

    def __truediv__(self, divisor: int) -> Self:
        if not isinstance(divisor, int):
            return NotImplemented
        if divisor == 0:
            raise ZeroDivisionError("Cannot divide by zero")
        return BasisPoints(value=self.value // divisor)

    def __neg__(self) -> Self:
        return BasisPoints(value=-self.value)

    def __abs__(self) -> Self:
        return BasisPoints(value=abs(self.value))

    def is_zero(self) -> bool:
        return self.value == 0

    def is_positive(self) -> bool:
        return self.value > 0

    def is_negative(self) -> bool:
        return self.value < 0


@dataclass(frozen=True, slots=True)
class Ratio:
    """
    Immutable ratio value object.

    Represents a ratio between two quantities (e.g., Sharpe ratio, price/earnings).
    """

    value: Decimal

    def __post_init__(self) -> None:
        """Validate and normalize ratio."""
        value = to_decimal(self.value)
        object.__setattr__(self, "value", value)

        if value.is_nan() or value.is_infinite():
            raise ValueError("Ratio cannot be NaN or infinite")

    @classmethod
    def from_division(cls, numerator: Decimal | float | int, denominator: Decimal | float | int) -> Self:
        """Create ratio from division."""
        num = to_decimal(numerator)
        den = to_decimal(denominator)
        if den == 0:
            raise ZeroDivisionError("Denominator cannot be zero")
        return cls(value=num / den)

    def __float__(self) -> float:
        return float(self.value)

    def __str__(self) -> str:
        return f"{self.value:.4f}"

    def __repr__(self) -> str:
        return f"Ratio(value={self.value})"

    # Comparison operators
    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Ratio):
            return NotImplemented
        return self.value == other.value

    def __lt__(self, other: Self) -> bool:
        if not isinstance(other, Ratio):
            return NotImplemented
        return self.value < other.value

    def __le__(self, other: Self) -> bool:
        return self < other or self == other

    def __gt__(self, other: Self) -> bool:
        return not self <= other

    def __ge__(self, other: Self) -> bool:
        return not self < other

    # Arithmetic operators
    def __mul__(self, other: Decimal | float | int) -> Self:
        if isinstance(other, (float, int)):
            other = Decimal(str(other))
        return Ratio(value=self.value * other)

    def __truediv__(self, other: Decimal | float | int) -> Self:
        if isinstance(other, (float, int)):
            other = Decimal(str(other))
        if other == 0:
            raise ZeroDivisionError("Cannot divide by zero")
        return Ratio(value=self.value / other)

    def __neg__(self) -> Self:
        return Ratio(value=-self.value)

    def __abs__(self) -> Self:
        return Ratio(value=abs(self.value))