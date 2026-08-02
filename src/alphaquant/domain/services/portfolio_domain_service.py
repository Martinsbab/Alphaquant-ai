"""
AlphaQuant AI - Portfolio Domain Service

Domain service for portfolio valuation, rebalancing instruction generation,
and analytics using pandas.
"""

from __future__ import annotations

from decimal import Decimal
from typing import Dict, List, Tuple
import pandas as pd
import numpy as np

from alphaquant.domain.entities.portfolio import Portfolio
from alphaquant.shared.kernel.types import OrderSide, Symbol
from alphaquant.shared.kernel.utils import (
    annualize_return,
    annualize_volatility,
    max_drawdown,
    sharpe_ratio,
    sortino_ratio,
)


class PortfolioDomainService:
    """
    Domain service for portfolio analytics, rebalancing math, and performance reporting.
    """

    def compute_rebalance_orders(
        self,
        portfolio: Portfolio,
        target_weights: Dict[Symbol, float],
        current_prices: Dict[Symbol, Decimal],
    ) -> List[Tuple[Symbol, OrderSide, Decimal]]:
        """
        Calculate required rebalance order parameters (symbol, side, quantity)
        to transition portfolio to target weights.

        Args:
            portfolio: Active portfolio.
            target_weights: Dictionary mapping symbol to target weight float (0.0 to 1.0).
            current_prices: Latest prices for assets.

        Returns:
            List of tuples: (Symbol, OrderSide, Quantity Decimal).
        """
        total_equity = float(portfolio.total_equity.amount)
        if total_equity <= 0:
            return []

        rebalance_instructions: List[Tuple[Symbol, OrderSide, Decimal]] = []

        for symbol, target_w in target_weights.items():
            if symbol not in current_prices or current_prices[symbol] <= Decimal("0"):
                continue

            price = float(current_prices[symbol])
            target_value = target_w * total_equity
            target_quantity = target_value / price

            existing_pos = portfolio.get_position(symbol)
            current_quantity = float(existing_pos.quantity) if existing_pos else 0.0

            diff_quantity = target_quantity - current_quantity

            if abs(diff_quantity) * price < 10.0:  # Ignore tiny threshold orders
                continue

            if diff_quantity > 0:
                side = OrderSide.BUY
                qty = Decimal(str(round(diff_quantity, 4)))
            else:
                side = OrderSide.SELL
                qty = Decimal(str(round(abs(diff_quantity), 4)))

            rebalance_instructions.append((symbol, side, qty))

        return rebalance_instructions

    def calculate_performance_summary(
        self, equity_curve: pd.Series, risk_free_rate: float = 0.02
    ) -> Dict[str, float]:
        """
        Calculate comprehensive performance metrics from an equity curve series.

        Args:
            equity_curve: Datetime-indexed pandas Series of portfolio total value.
            risk_free_rate: Annualized risk-free rate.

        Returns:
            Dictionary of metrics (Total Return, Annualized Return, Volatility, Sharpe, Sortino, Max Drawdown).
        """
        if equity_curve.empty or len(equity_curve) < 2:
            return {
                "total_return": 0.0,
                "annualized_return": 0.0,
                "volatility": 0.0,
                "sharpe_ratio": 0.0,
                "sortino_ratio": 0.0,
                "max_drawdown": 0.0,
            }

        returns = equity_curve.pct_change().dropna()
        total_ret = float((equity_curve.iloc[-1] - equity_curve.iloc[0]) / equity_curve.iloc[0])
        ann_ret = annualize_return(returns)
        ann_vol = annualize_volatility(returns)
        sharpe = sharpe_ratio(returns, risk_free=risk_free_rate)
        sortino = sortino_ratio(returns, risk_free=risk_free_rate)
        max_dd, _, _ = max_drawdown(returns)

        return {
            "total_return": total_ret,
            "annualized_return": ann_ret,
            "volatility": ann_vol,
            "sharpe_ratio": sharpe,
            "sortino_ratio": sortino,
            "max_drawdown": float(max_dd),
        }
