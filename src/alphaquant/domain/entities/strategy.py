"""
AlphaQuant AI - Strategy Domain Entity

Represents a trading strategy entity in the domain.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict

from alphaquant.shared.kernel.types import (
    StrategyId,
    Timestamp,
    now_utc,
)
from alphaquant.shared.kernel.utils import generate_id


@dataclass
class Strategy:
    """
    Strategy domain entity.

    Tracks strategy metadata, configuration parameters, and operational status.
    """

    name: str
    description: str
    category: str = "Quantitative"
    parameters: Dict[str, Any] = field(default_factory=dict)
    is_active: bool = True
    id: StrategyId = field(default_factory=lambda: StrategyId(generate_id()))
    created_at: Timestamp = field(default_factory=lambda: Timestamp(now_utc()))
    updated_at: Timestamp = field(default_factory=lambda: Timestamp(now_utc()))

    def activate(self) -> None:
        """Activate the strategy."""
        self.is_active = True
        self.updated_at = Timestamp(now_utc())

    def deactivate(self) -> None:
        """Deactivate the strategy."""
        self.is_active = False
        self.updated_at = Timestamp(now_utc())

    def update_parameters(self, params: Dict[str, Any]) -> None:
        """
        Update strategy configuration parameters.

        Args:
            params: Dictionary of parameters to update.
        """
        self.parameters.update(params)
        self.updated_at = Timestamp(now_utc())

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Strategy):
            return NotImplemented
        return self.id == other.id

    def __hash__(self) -> int:
        return hash(self.id)
