"""
AlphaQuant AI - Identifier Value Objects

Immutable value objects for domain entity identifiers.
Each identifier type provides type safety and validation.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from typing import Self, TypeVar

from alphaquant.shared.kernel.types import StrUUID

T = TypeVar("T", bound="EntityId")


@dataclass(frozen=True, slots=True)
class EntityId:
    """
    Base identifier for domain entities.

    Wraps a UUID string with type safety.
    """

    value: StrUUID

    def __post_init__(self) -> None:
        """Validate UUID format."""
        if not isinstance(self.value, str):
            raise TypeError(f"EntityId must be string, got {type(self.value)}")
        try:
            uuid.UUID(self.value)
        except ValueError:
            raise ValueError(f"Invalid UUID format: {self.value}")

    @classmethod
    def generate(cls) -> Self:
        """Generate a new random ID."""
        return cls(value=str(uuid.uuid4()))

    @classmethod
    def from_string(cls, value: str) -> Self:
        """Create ID from string."""
        return cls(value=value)

    def __str__(self) -> str:
        return self.value

    def __repr__(self) -> str:
        return f"{self.__class__.__name__}(value='{self.value}')"

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, EntityId):
            return NotImplemented
        return self.value == other.value

    def __hash__(self) -> int:
        return hash(self.value)


# --- Specific Identifier Types ---


@dataclass(frozen=True, slots=True)
class SymbolId(EntityId):
    """Trading symbol identifier."""

    @classmethod
    def from_symbol(cls, symbol: str) -> Self:
        """Create ID from symbol string."""
        return cls(value=symbol.upper().strip())


@dataclass(frozen=True, slots=True)
class OrderId(EntityId):
    """Order identifier."""

    pass


@dataclass(frozen=True, slots=True)
class TradeId(EntityId):
    """Trade identifier."""

    pass


@dataclass(frozen=True, slots=True)
class PortfolioId(EntityId):
    """Portfolio identifier."""

    pass


@dataclass(frozen=True, slots=True)
class StrategyId(EntityId):
    """Strategy identifier."""

    pass


@dataclass(frozen=True, slots=True)
class SignalId(EntityId):
    """Signal identifier."""

    pass


@dataclass(frozen=True, slots=True)
class AccountId(EntityId):
    """Account identifier."""

    pass


@dataclass(frozen=True, slots=True)
class CorrelationId(EntityId):
    """Correlation ID for request tracing."""

    @classmethod
    def generate(cls) -> Self:
        """Generate a new correlation ID."""
        return cls(value=str(uuid.uuid4()))