"""
AlphaQuant AI - Portfolio Value Objects

Immutable value objects for portfolio management concepts.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from typing import Optional
from enum import Enum

from alphaquant.domain.value_objects.money import Money, Price, Quantity
from alphaquant.domain.value_objects.percentage import Percentage, BasisPoints
from alphaquant.domain.value_objects.identifiers import PortfolioId, SymbolId, StrategyId


class RebalanceReason(str, Enum):
    """Reason for portfolio rebalancing."""

    SCHEDULED = "scheduled"
    DRIFT_THRESHOLD = "drift_threshold"
    RISK_LIMIT = "risk_limit"
    CASH_FLOW = "cash_flow"
    SIGNAL = "signal"
    MANUAL = "manual"
    TAX_LOSS_HARVESTING = "tax_loss_harvesting"
    CORPORATE_ACTION = "corporate_action"


class RebalanceStatus(str, Enum):
    """Rebalancing status."""

    PENDING = "pending"
    CALCULATING = "calculating"
    SUBMITTING_ORDERS = "submitting_orders"
    EXECUTING = "executing"
    COMPLETED = "completed"
    PARTIAL = "partial"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass(frozen=True, slots=True)
class PortfolioWeight:
    """
    Portfolio weight for a single position.

    Represents target or current weight of a symbol in portfolio.
    """

    symbol: SymbolId
    weight: Percentage  # As decimal (0.10 = 10%)
    quantity: Optional[Quantity] = None
    notional: Optional[Money] = None
    current_price: Optional[Price] = None

    @classmethod
    def from_notional(cls, symbol: SymbolId, notional: Money, portfolio_value: Money) -> PortfolioWeight:
        """Create weight from notional and portfolio value."""
        if portfolio_value.amount == 0:
            weight = Percentage.zero()
        else:
            weight = Percentage.from_decimal(notional.amount / portfolio_value.amount)
        return cls(symbol=symbol, weight=weight, notional=notional)

    @classmethod
    def from_quantity(cls, symbol: SymbolId, quantity: Quantity, price: Price, portfolio_value: Money) -> PortfolioWeight:
        """Create weight from quantity and price."""
        notional = price * quantity
        return cls.from_notional(symbol, notional, portfolio_value)

    def get_quantity(self, portfolio_value: Money, price: Price) -> Quantity:
        """Calculate required quantity for this weight."""
        if self.quantity is not None:
            return self.quantity
        target_notional = portfolio_value * self.weight.to_decimal()
        return target_notional / price


@dataclass(frozen=True, slots=True)
class AllocationTarget:
    """
    Target allocation for portfolio optimization.

    Specifies target weights, constraints, and objectives for optimization.
    """

    portfolio_id: PortfolioId
    target_weights: dict[SymbolId, Percentage]
    benchmark_weights: Optional[dict[SymbolId, Percentage]] = None

    # Constraints
    min_weight: Percentage = Percentage.zero()
    max_weight: Percentage = Percentage.from_percent(20)  # 20%
    max_sector_weight: Percentage = Percentage.from_percent(30)  # 30%
    max_turnover: Percentage = Percentage.from_percent(50)  # 50%
    min_positions: int = 10
    max_positions: int = 100

    # Risk constraints
    max_leverage: Decimal = Decimal("1.0")
    max_tracking_error: Optional[Percentage] = None
    risk_budget: Optional[dict[str, Percentage]] = None  # Factor risk budgets

    # Transaction costs
    commission_bps: BasisPoints = field(default_factory=lambda: BasisPoints.from_decimal(10))
    slippage_bps: BasisPoints = field(default_factory=lambda: BasisPoints.from_decimal(5))

    # Objective
    objective: str = "max_sharpe"  # max_sharpe, min_variance, max_diversification, risk_parity, target_return
    target_return: Optional[Percentage] = None
    risk_free_rate: Percentage = Percentage.from_percent(2)  # 2%

    # Metadata
    created_at: datetime = field(default_factory=datetime.now)
    version: str = "1.0.0"
    metadata: dict = field(default_factory=dict)

    def __post_init__(self) -> None:
        """Validate allocation target."""
        if not self.target_weights:
            raise ValueError("Target weights cannot be empty")

        # Check weights sum to approximately 100%
        total_weight = sum(w.to_decimal() for w in self.target_weights.values())
        if abs(total_weight - Decimal("1")) > Decimal("0.05"):  # Allow 5% tolerance
            raise ValueError(f"Target weights sum to {total_weight:.2%}, expected ~100%")


@dataclass(frozen=True, slots=True)
class RebalanceInstruction:
    """
    Single rebalancing instruction.

    Represents a trade needed to move from current to target allocation.
    """

    symbol: SymbolId
    target_weight: Percentage
    current_weight: Percentage
    target_quantity: Quantity
    current_quantity: Quantity
    trade_quantity: Quantity  # Positive = buy, Negative = sell
    estimated_price: Price
    estimated_notional: Money
    estimated_commission: Money
    estimated_slippage: Money
    side: str  # "buy" or "sell"
    reason: RebalanceReason
    priority: int = 0  # Higher = execute first
    metadata: dict = field(default_factory=dict)

    @property
    def weight_change(self) -> Percentage:
        """Weight change (target - current)."""
        return Percentage(value=self.target_weight.value - self.current_weight.value)

    @property
    def is_buy(self) -> bool:
        """Check if this is a buy order."""
        return self.trade_quantity.value > 0

    @property
    def is_sell(self) -> bool:
        """Check if this is a sell order."""
        return self.trade_quantity.value < 0

    @property
    def turnover_contribution(self) -> Percentage:
        """Contribution to portfolio turnover."""
        return Percentage.from_decimal(abs(self.trade_quantity.value) * self.estimated_price.value / 2)


@dataclass(frozen=True, slots=True)
class RebalancePlan:
    """
    Complete rebalancing plan.

    Contains all instructions, estimates, and metadata for a rebalancing operation.
    """

    plan_id: str
    portfolio_id: PortfolioId
    target_allocation: AllocationTarget
    current_weights: dict[SymbolId, Percentage]
    instructions: list[RebalanceInstruction]
    total_turnover: Percentage
    estimated_commission: Money
    estimated_slippage: Money
    estimated_total_cost: Money
    estimated_tracking_error: Optional[Percentage] = None
    status: RebalanceStatus = RebalanceStatus.PENDING
    reason: RebalanceReason = RebalanceReason.SCHEDULED
    created_at: datetime = field(default_factory=datetime.now)
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    executed_instructions: list[RebalanceInstruction] = field(default_factory=list)
    failed_instructions: list[RebalanceInstruction] = field(default_factory=list)
    metadata: dict = field(default_factory=dict)

    @property
    def is_complete(self) -> bool:
        """Check if rebalancing is complete."""
        return self.status in (RebalanceStatus.COMPLETED, RebalanceStatus.FAILED, RebalanceStatus.CANCELLED)

    @property
    def progress(self) -> Percentage:
        """Get completion progress as percentage."""
        if not self.instructions:
            return Percentage.zero()
        executed = len(self.executed_instructions)
        total = len(self.instructions)
        return Percentage.from_decimal(Decimal(executed) / Decimal(total))


@dataclass(frozen=True, slots=True)
class OptimizationResult:
    """
    Portfolio optimization result.

    Contains optimal weights, metrics, and diagnostics.
    """

    success: bool
    optimal_weights: dict[SymbolId, Percentage]
    expected_return: Percentage
    expected_volatility: Percentage
    sharpe_ratio: Decimal
    sortino_ratio: Optional[Decimal] = None
    calmar_ratio: Optional[Decimal] = None
    max_drawdown: Optional[Percentage] = None

    # Risk decomposition
    factor_contributions: dict[str, Percentage] = field(default_factory=dict)
    specific_risk: Optional[Percentage] = None
    systematic_risk: Optional[Percentage] = None

    # Constraints satisfaction
    constraints_satisfied: bool = True
    constraint_violations: list[str] = field(default_factory=list)

    # Performance
    iterations: int = 0
    solve_time_ms: float = 0.0
    objective_value: Decimal = Decimal("0")

    # Method info
    method: str = "unknown"
    solver: str = "unknown"
    metadata: dict = field(default_factory=dict)

    def to_allocation_target(self, portfolio_id: PortfolioId, **kwargs) -> AllocationTarget:
        """Convert optimization result to allocation target."""
        return AllocationTarget(
            portfolio_id=portfolio_id,
            target_weights=self.optimal_weights,
            **kwargs,
        )

    def __str__(self) -> str:
        return f"OptimizationResult(success={self.success}, sharpe={self.sharpe_ratio:.3f}, weights={len(self.optimal_weights)})"


@dataclass(frozen=True, slots=True)
class PortfolioSnapshot:
    """
    Portfolio state snapshot at a point in time.

    Immutable record of portfolio composition and metrics.
    """

    portfolio_id: PortfolioId
    timestamp: datetime = field(default_factory=datetime.now)

    # Holdings
    positions: dict[SymbolId, Quantity] = field(default_factory=dict)
    weights: dict[SymbolId, Percentage] = field(default_factory=dict)
    prices: dict[SymbolId, Price] = field(default_factory=dict)
    notional_values: dict[SymbolId, Money] = field(default_factory=dict)

    # Cash
    cash_balance: Money = field(default_factory=lambda: Money.zero())
    total_value: Money = field(default_factory=lambda: Money.zero())

    # Metrics
    daily_pnl: Money = field(default_factory=lambda: Money.zero())
    daily_return: Percentage = field(default_factory=Percentage.zero)
    unrealized_pnl: Money = field(default_factory=lambda: Money.zero())
    realized_pnl: Money = field(default_factory=lambda: Money.zero())

    # Risk
    var_95: Optional[Money] = None
    leverage: Decimal = Decimal("1.0")
    gross_exposure: Money = field(default_factory=lambda: Money.zero())
    net_exposure: Money = field(default_factory=lambda: Money.zero())

    # Performance
    total_return: Percentage = field(default_factory=Percentage.zero)
    sharpe_ratio: Optional[Decimal] = None
    max_drawdown: Optional[Percentage] = None

    metadata: dict = field(default_factory=dict)

    def get_position_weight(self, symbol: SymbolId) -> Percentage:
        """Get weight for a symbol."""
        return self.weights.get(symbol, Percentage.zero())

    def get_position_notional(self, symbol: SymbolId) -> Money:
        """Get notional value for a symbol."""
        return self.notional_values.get(symbol, Money.zero())