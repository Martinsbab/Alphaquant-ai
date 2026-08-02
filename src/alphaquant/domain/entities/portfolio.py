"""
AlphaQuant AI - Portfolio Domain Entity

Aggregate root representing an investment portfolio holding cash and asset positions.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Dict, Optional

from alphaquant.domain.entities.position import Position
from alphaquant.domain.exceptions.domain_exceptions import (
    InsufficientFundsError,
    PositionNotFoundError,
)
from alphaquant.shared.kernel.types import (
    Currency,
    EntityId,
    Money,
    OrderSide,
    PortfolioId,
    Symbol,
    Timestamp,
    now_utc,
)
from alphaquant.shared.kernel.utils import generate_id, round_price, round_quantity


@dataclass
class Portfolio:
    """
    Portfolio aggregate root domain entity.

    Tracks cash balances, active positions, total valuation, risk exposure,
    and allocation weights across assets.
    """

    name: str
    base_currency: Currency = Currency("USD")
    cash_balance: Decimal = Decimal("100000.00")
    account_id: Optional[EntityId] = None
    description: Optional[str] = None
    positions: Dict[Symbol, Position] = field(default_factory=dict)
    id: PortfolioId = field(default_factory=lambda: PortfolioId(generate_id()))
    created_at: Timestamp = field(default_factory=lambda: Timestamp(now_utc()))
    updated_at: Timestamp = field(default_factory=lambda: Timestamp(now_utc()))

    @property
    def total_positions_value(self) -> Money:
        """Calculate total market value of all open positions."""
        total = sum((pos.market_value.amount for pos in self.positions.values()), Decimal("0"))
        return Money(amount=total, currency=self.base_currency)

    @property
    def cash(self) -> Money:
        """Get current cash balance as Money object."""
        return Money(amount=self.cash_balance, currency=self.base_currency)

    @property
    def total_equity(self) -> Money:
        """Calculate total equity (Cash + Positions Market Value)."""
        return self.cash + self.total_positions_value

    @property
    def unrealized_pnl(self) -> Money:
        """Sum unrealized PnL across all open positions."""
        total = sum((pos.unrealized_pnl.amount for pos in self.positions.values()), Decimal("0"))
        return Money(amount=total, currency=self.base_currency)

    @property
    def realized_pnl(self) -> Money:
        """Sum realized PnL across all positions."""
        total = sum((pos.realized_pnl.amount for pos in self.positions.values()), Decimal("0"))
        return Money(amount=total, currency=self.base_currency)

    def deposit_cash(self, amount: Decimal) -> None:
        """
        Deposit cash into portfolio.

        Args:
            amount: Amount of cash to deposit.

        Raises:
            ValueError: If deposit amount is non-positive.
        """
        if amount <= Decimal("0"):
            raise ValueError(f"Deposit amount must be positive, got {amount}")
        self.cash_balance += amount
        self.updated_at = Timestamp(now_utc())

    def withdraw_cash(self, amount: Decimal) -> None:
        """
        Withdraw cash from portfolio.

        Args:
            amount: Amount of cash to withdraw.

        Raises:
            InsufficientFundsError: If withdrawal exceeds available cash balance.
        """
        if amount <= Decimal("0"):
            raise ValueError(f"Withdrawal amount must be positive, got {amount}")
        if amount > self.cash_balance:
            raise InsufficientFundsError(
                required=amount,
                available=self.cash_balance,
                currency=str(self.base_currency),
            )
        self.cash_balance -= amount
        self.updated_at = Timestamp(now_utc())

    def get_position(self, symbol: Symbol) -> Optional[Position]:
        """
        Get position for symbol if present.

        Args:
            symbol: Symbol identifier.

        Returns:
            Position entity if found, else None.
        """
        return self.positions.get(symbol)

    def apply_execution(
        self,
        symbol: Symbol,
        side: OrderSide,
        quantity: Decimal,
        price: Decimal,
        commission: Decimal = Decimal("0"),
    ) -> Optional[Money]:
        """
        Process a trade execution and adjust portfolio position and cash balance.

        Args:
            symbol: Symbol traded.
            side: OrderSide (BUY/SELL).
            quantity: Executed quantity.
            price: Executed price.
            commission: Execution commission fee.

        Returns:
            Realized PnL Money object if position was reduced, else None.
        """
        gross_cost = quantity * price
        total_cash_outflow = gross_cost + commission if side == OrderSide.BUY else commission - gross_cost

        # Validate cash availability for BUY
        if side == OrderSide.BUY and gross_cost + commission > self.cash_balance:
            raise InsufficientFundsError(
                required=gross_cost + commission,
                available=self.cash_balance,
                currency=str(self.base_currency),
            )

        self.cash_balance -= total_cash_outflow

        position = self.positions.get(symbol)
        realized_pnl: Optional[Money] = None

        if position is None:
            if side == OrderSide.BUY:
                position = Position(
                    portfolio_id=self.id,
                    symbol=symbol,
                    quantity=quantity,
                    average_entry_price=price,
                    current_price=price,
                    currency=self.base_currency,
                )
                self.positions[symbol] = position
            else:
                raise PositionNotFoundError(symbol, portfolio_id=self.id)
        else:
            if side == OrderSide.BUY:
                if position.is_long:
                    position.increase(quantity, price)
                else:
                    # Closing short position partially or completely
                    realized_pnl = position.decrease(quantity, price)
            else:  # SELL
                if position.is_long:
                    realized_pnl = position.decrease(quantity, price)
                else:
                    position.increase(quantity, price)

            if position.is_closed:
                del self.positions[symbol]

        self.updated_at = Timestamp(now_utc())
        return realized_pnl

    def update_market_price(self, symbol: Symbol, price: Decimal) -> None:
        """
        Update market mark price for a position in portfolio.

        Args:
            symbol: Asset symbol.
            price: Latest market price.
        """
        position = self.positions.get(symbol)
        if position:
            position.update_price(price)
            self.updated_at = Timestamp(now_utc())

    def get_allocation_weights(self) -> Dict[Symbol, float]:
        """
        Calculate current asset weights as fraction of total equity.

        Returns:
            Dictionary mapping symbol to weight float.
        """
        total = float(self.total_equity.amount)
        if total == 0:
            return {}
        weights: Dict[Symbol, float] = {}
        for sym, pos in self.positions.items():
            weights[sym] = float(pos.market_value.amount) / total
        return weights

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Portfolio):
            return NotImplemented
        return self.id == other.id

    def __hash__(self) -> int:
        return hash(self.id)
