"""
AlphaQuant AI - External Service Ports

Abstract service port contracts for external infrastructure adapters (Market Data, Execution, Risk, Optimizer).
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import datetime
from decimal import Decimal
from typing import Dict, List, Optional
import pandas as pd

from alphaquant.domain.entities.order import Order
from alphaquant.domain.entities.portfolio import Portfolio
from alphaquant.shared.kernel.types import OrderId, PortfolioId, Symbol


class MarketDataPort(ABC):
    """Abstract port interface for fetching market data."""

    @abstractmethod
    async def get_latest_price(self, symbol: Symbol) -> Decimal:
        """Fetch latest price for symbol."""
        ...

    @abstractmethod
    async def get_historical_bars(
        self,
        symbols: List[Symbol],
        start: datetime,
        end: Optional[datetime] = None,
        interval: str = "1d",
    ) -> pd.DataFrame:
        """Fetch historical OHLCV data as a multi-index pandas DataFrame."""
        ...


class ExecutionPort(ABC):
    """Abstract port interface for order execution venue / broker adapter."""

    @abstractmethod
    async def submit_order(self, order: Order) -> Order:
        """Submit order to execution venue."""
        ...

    @abstractmethod
    async def cancel_order(self, order_id: OrderId) -> bool:
        """Cancel active order at execution venue."""
        ...


class RiskManagerPort(ABC):
    """Abstract port interface for risk management checks."""

    @abstractmethod
    async def evaluate_order_risk(self, portfolio: Portfolio, order: Order) -> bool:
        """
        Check if proposed order satisfies pre-trade risk constraints.

        Returns:
            True if order is allowed, False if rejected by risk check.
        """
        ...

    @abstractmethod
    async def evaluate_portfolio_risk(self, portfolio: Portfolio) -> List[str]:
        """
        Evaluate overall portfolio risk against limit thresholds.

        Returns:
            List of breach description warnings or error messages.
        """
        ...


class PortfolioOptimizerPort(ABC):
    """Abstract port interface for portfolio optimization algorithms."""

    @abstractmethod
    def optimize(
        self,
        expected_returns: pd.Series,
        cov_matrix: pd.DataFrame,
        method: str = "mean_variance",
        target_return: Optional[float] = None,
    ) -> Dict[Symbol, float]:
        """
        Compute optimal target portfolio weights.

        Args:
            expected_returns: Series of expected returns per asset symbol.
            cov_matrix: Annualized covariance matrix DataFrame.
            method: Optimization method name.
            target_return: Optional target return parameter.

        Returns:
            Dictionary of asset symbol to target portfolio weight floats.
        """
        ...


__all__ = [
    "MarketDataPort",
    "ExecutionPort",
    "RiskManagerPort",
    "PortfolioOptimizerPort",
]
