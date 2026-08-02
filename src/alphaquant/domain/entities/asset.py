"""
AlphaQuant AI - Asset Domain Entity

Represents a tradable financial instrument within the platform.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from typing import Any, Optional

from alphaquant.domain.exceptions.domain_exceptions import InvalidOrderError
from alphaquant.shared.kernel.types import (
    AssetClass,
    Currency,
    EntityId,
    Exchange,
    Symbol,
    Timestamp,
    now_utc,
)
from alphaquant.shared.kernel.utils import generate_id, round_price, round_quantity


@dataclass
class Asset:
    """
    Asset domain entity representing a financial instrument.

    Encapsulates exchange specifications, tick size, lot size, currency,
    and trading rule constraints.
    """

    symbol: Symbol
    name: str
    asset_class: AssetClass
    exchange: Exchange
    currency: Currency = Currency("USD")
    tick_size: Decimal = Decimal("0.01")
    lot_size: Decimal = Decimal("1")
    min_quantity: Decimal = Decimal("1")
    margin_requirement: Decimal = Decimal("1.0")
    is_active: bool = True
    id: EntityId = field(default_factory=lambda: EntityId(generate_id()))
    created_at: Timestamp = field(default_factory=lambda: Timestamp(now_utc()))
    updated_at: Timestamp = field(default_factory=lambda: Timestamp(now_utc()))
    metadata: dict[str, Any] = field(default_factory=dict)

    def validate_price(self, price: Decimal) -> Decimal:
        """
        Validate and round a price according to asset tick size.

        Args:
            price: Order limit or stop price.

        Returns:
            Rounded Decimal price compliant with tick size.

        Raises:
            InvalidOrderError: If price is non-positive.
        """
        if price <= Decimal("0"):
            raise InvalidOrderError(f"Price for asset {self.symbol} must be positive, got {price}")

        from decimal import ROUND_HALF_UP

        # Quantize to tick size
        rounded = (price / self.tick_size).quantize(Decimal("1"), rounding=ROUND_HALF_UP) * self.tick_size
        return round_price(rounded)

    def validate_quantity(self, quantity: Decimal) -> Decimal:
        """
        Validate and round a quantity according to asset lot size and minimum quantity.

        Args:
            quantity: Order quantity.

        Returns:
            Rounded Decimal quantity compliant with lot size.

        Raises:
            InvalidOrderError: If quantity is less than min_quantity.
        """
        if quantity < self.min_quantity:
            raise InvalidOrderError(
                f"Quantity {quantity} for asset {self.symbol} is below minimum required {self.min_quantity}"
            )

        from decimal import ROUND_HALF_UP

        # Quantize to lot size
        rounded = (quantity / self.lot_size).quantize(Decimal("1"), rounding=ROUND_HALF_UP) * self.lot_size
        return round_quantity(rounded)

    def deactivate(self) -> None:
        """Deactivate trading for this asset."""
        self.is_active = False
        self.updated_at = Timestamp(now_utc())

    def activate(self) -> None:
        """Activate trading for this asset."""
        self.is_active = True
        self.updated_at = Timestamp(now_utc())

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Asset):
            return NotImplemented
        return self.id == other.id

    def __hash__(self) -> int:
        return hash(self.id)
