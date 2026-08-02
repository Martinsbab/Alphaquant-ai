"""
AlphaQuant AI - Risk Value Objects

Immutable value objects for risk management concepts.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from typing import Optional
from enum import Enum

from alphaquant.domain.value_objects.money import Money, Price, Quantity
from alphaquant.domain.value_objects.percentage import Percentage, BasisPoints
from alphaquant.domain.value_objects.identifiers import PortfolioId, SymbolId


class RiskLimitType(str, Enum):
    """Risk limit type enumeration."""

    POSITION_SIZE = "position_size"
    SECTOR_EXPOSURE = "sector_exposure"
    SINGLE_STOCK_CONCENTRATION = "single_stock_concentration"
    PORTFOLIO_LEVERAGE = "portfolio_leverage"
    VAR = "var"
    EXPECTED_SHORTFALL = "expected_shortfall"
    MAX_DRAWDOWN = "max_drawdown"
    DAILY_LOSS = "daily_loss"
    CORRELATION = "correlation"
    LIQUIDITY = "liquidity"
    CUSTOM = "custom"


class RiskAction(str, Enum):
    """Action to take when risk limit is breached."""

    WARN = "warn"
    REDUCE_POSITION = "reduce_position"
    CLOSE_POSITION = "close_position"
    BLOCK_NEW_ORDERS = "block_new_orders"
    LIQUIDATE_PORTFOLIO = "liquidate_portfolio"
    CUSTOM = "custom"


@dataclass(frozen=True, slots=True)
class RiskLimit:
    """
    Immutable risk limit definition.

    Defines a risk limit with threshold, action, and scope.
    """

    limit_type: RiskLimitType
    name: str
    threshold: Percentage | BasisPoints | Decimal
    action: RiskAction = RiskAction.WARN
    scope: str = "portfolio"  # "portfolio", "strategy", "symbol", "sector"
    symbol: Optional[SymbolId] = None
    strategy_id: Optional[str] = None
    enabled: bool = True
    description: str = ""
    metadata: dict = field(default_factory=dict)

    def __post_init__(self) -> None:
        """Validate risk limit."""
        if isinstance(self.threshold, (Percentage, BasisPoints)):
            pass  # Valid
        elif isinstance(self.threshold, Decimal):
            object.__setattr__(self, "threshold", Percentage(value=self.threshold))
        else:
            raise ValueError(f"Invalid threshold type: {type(self.threshold)}")

    def is_breached(self, current_value: Percentage | BasisPoints | Decimal) -> bool:
        """Check if current value breaches this limit."""
        if isinstance(current_value, (Percentage, BasisPoints)):
            current = current_value.to_decimal() if isinstance(current_value, Percentage) else current_value.to_decimal()
        else:
            current = current_value

        threshold = self.threshold.to_decimal() if isinstance(self.threshold, (Percentage, BasisPoints)) else self.threshold

        return current > threshold

    def get_utilization(self, current_value: Percentage | BasisPoints | Decimal) -> Percentage:
        """Get limit utilization as percentage (0-100%)."""
        if isinstance(current_value, (Percentage, BasisPoints)):
            current = current_value.to_decimal() if isinstance(current_value, Percentage) else current_value.to_decimal()
        else:
            current = current_value

        threshold = self.threshold.to_decimal() if isinstance(self.threshold, (Percentage, BasisPoints)) else self.threshold

        if threshold == 0:
            return Percentage.zero()

        utilization = current / threshold
        return Percentage.from_decimal(min(utilization, Decimal("10")))  # Cap at 1000%


@dataclass(frozen=True, slots=True)
class PositionLimit:
    """
    Position size limit for a symbol or portfolio.

    Can be absolute (shares/dollar) or relative (percentage of portfolio).
    """

    symbol: Optional[SymbolId] = None
    portfolio_id: Optional[PortfolioId] = None
    max_quantity: Optional[Quantity] = None
    max_notional: Optional[Money] = None
    max_percentage: Optional[Percentage] = None
    max_percentage_of_nav: Optional[Percentage] = None
    max_percentage_of_adv: Optional[Percentage] = None  # % of Average Daily Volume
    long_only: bool = False
    short_only: bool = False

    def __post_init__(self) -> None:
        """Validate at least one limit is set."""
        if not any(
            [
                self.max_quantity,
                self.max_notional,
                self.max_percentage,
                self.max_percentage_of_nav,
                self.max_percentage_of_adv,
            ]
        ):
            raise ValueError("At least one limit must be specified")

    def check_quantity(self, quantity: Quantity, current_price: Price, portfolio_value: Money) -> tuple[bool, str]:
        """Check if quantity violates limits. Returns (is_valid, message)."""
        notional = current_price * quantity

        if self.max_quantity and quantity.value > self.max_quantity.value:
            return False, f"Quantity {quantity} exceeds max {self.max_quantity}"

        if self.max_notional and notional > self.max_notional:
            return False, f"Notional {notional} exceeds max {self.max_notional}"

        if self.max_percentage and portfolio_value.amount > 0:
            pct = Percentage.from_decimal(notional.amount / portfolio_value.amount)
            if pct > self.max_percentage:
                return False, f"Position {pct} exceeds max {self.max_percentage}"

        if self.long_only and quantity.value < 0:
            return False, "Long-only position limit violated"

        if self.short_only and quantity.value > 0:
            return False, "Short-only position limit violated"

        return True, "OK"


@dataclass(frozen=True, slots=True)
class DrawdownLimit:
    """Maximum drawdown limit."""

    max_drawdown: Percentage  # e.g., 20% = 0.20
    lookback_days: int = 252
    action: RiskAction = RiskAction.REDUCE_POSITION
    portfolio_id: Optional[PortfolioId] = None

    def is_breached(self, current_drawdown: Percentage) -> bool:
        """Check if drawdown limit is breached."""
        return current_drawdown.value > self.max_drawdown.value


@dataclass(frozen=True, slots=True)
class VaRLimit:
    """Value at Risk limit."""

    confidence_level: Percentage = Percentage.from_percent(95)  # 95%
    max_var: Money = field(default_factory=lambda: Money.zero())
    time_horizon_days: int = 1
    method: str = "historical"  # historical, parametric, monte_carlo
    action: RiskAction = RiskAction.REDUCE_POSITION
    portfolio_id: Optional[PortfolioId] = None

    def is_breached(self, current_var: Money) -> bool:
        """Check if VaR limit is breached."""
        return current_var > self.max_var


@dataclass(frozen=True, slots=True)
class ConcentrationLimit:
    """Concentration limit for single position or sector."""

    max_single_position: Percentage = Percentage.from_percent(10)  # 10%
    max_sector_exposure: Percentage = Percentage.from_percent(30)  # 30%
    max_correlation_cluster: Percentage = Percentage.from_percent(40)  # 40%
    action: RiskAction = RiskAction.REDUCE_POSITION
    portfolio_id: Optional[PortfolioId] = None

    def check_single_position(self, position_weight: Percentage) -> tuple[bool, str]:
        """Check single position concentration."""
        if position_weight > self.max_single_position:
            return False, f"Position {position_weight} exceeds max {self.max_single_position}"
        return True, "OK"

    def check_sector(self, sector_weight: Percentage) -> tuple[bool, str]:
        """Check sector concentration."""
        if sector_weight > self.max_sector_exposure:
            return False, f"Sector {sector_weight} exceeds max {self.max_sector_exposure}"
        return True, "OK"


@dataclass(frozen=True, slots=True)
class RiskMetrics:
    """
    Portfolio risk metrics snapshot.

    Immutable snapshot of risk metrics at a point in time.
    """

    portfolio_id: PortfolioId
    timestamp: datetime = field(default_factory=datetime.now)

    # VaR metrics
    var_95_1d: Optional[Money] = None
    var_99_1d: Optional[Money] = None
    var_95_10d: Optional[Money] = None
    expected_shortfall_95: Optional[Money] = None
    expected_shortfall_99: Optional[Money] = None

    # Drawdown metrics
    current_drawdown: Optional[Percentage] = None
    max_drawdown: Optional[Percentage] = None
    max_drawdown_duration_days: Optional[int] = None

    # Volatility metrics
    portfolio_volatility: Optional[Percentage] = None
    tracking_error: Optional[Percentage] = None
    beta: Optional[Decimal] = None

    # Exposure metrics
    gross_exposure: Optional[Money] = None
    net_exposure: Optional[Money] = None
    long_exposure: Optional[Money] = None
    short_exposure: Optional[Money] = None
    leverage: Optional[Decimal] = None

    # Concentration metrics
    max_position_weight: Optional[Percentage] = None
    max_sector_weight: Optional[Percentage] = None
    herfindahl_index: Optional[Decimal] = None  # Concentration measure
    effective_number_of_positions: Optional[int] = None

    # Factor exposures
    factor_exposures: dict = field(default_factory=dict)
    factor_contributions: dict = field(default_factory=dict)

    # Correlation metrics
    avg_correlation: Optional[Decimal] = None
    max_correlation: Optional[Decimal] = None

    # Stress test results
    stress_test_results: dict = field(default_factory=dict)

    metadata: dict = field(default_factory=dict)

    def __str__(self) -> str:
        return f"RiskMetrics(portfolio={self.portfolio_id}, timestamp={self.timestamp})"


@dataclass(frozen=True, slots=True)
class RiskAlert:
    """Risk limit breach alert."""

    alert_id: str
    portfolio_id: PortfolioId
    limit: RiskLimit
    current_value: Percentage | BasisPoints | Decimal | Money
    threshold: Percentage | BasisPoints | Decimal | Money
    utilization: Percentage
    severity: str  # "info", "warning", "critical"
    action_taken: Optional[str] = None
    timestamp: datetime = field(default_factory=datetime.now)
    acknowledged: bool = False
    acknowledged_by: Optional[str] = None
    acknowledged_at: Optional[datetime] = None
    metadata: dict = field(default_factory=dict)

    @property
    def is_critical(self) -> bool:
        return self.severity == "critical"