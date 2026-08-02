"""
AlphaQuant AI - Backtesting Performance Metrics Evaluator

Calculates quantitative backtest statistics: CAGR, Sharpe, Sortino, Calmar, Max Drawdown, Win Rate, Profit Factor.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import List, Optional, Tuple
import logging
import numpy as np
import pandas as pd

from alphaquant.domain.entities.trade import Trade
from alphaquant.shared.utils import (
    annualize_return,
    annualize_volatility,
    max_drawdown,
    sharpe_ratio,
    sortino_ratio,
)

logger = logging.getLogger(__name__)


@dataclass
class BacktestMetrics:
    """Dataclass holding complete backtesting metrics summary."""

    initial_capital: Decimal
    final_equity: Decimal
    total_return: Decimal
    cagr: Optional[Decimal]
    sharpe_ratio: Optional[Decimal]
    sortino_ratio: Optional[Decimal]
    calmar_ratio: Optional[Decimal]
    max_drawdown: Optional[Decimal]
    win_rate: Optional[Decimal]
    profit_factor: Optional[Decimal]
    expectancy: Optional[Decimal]
    total_trades: int
    winning_trades: int
    losing_trades: int


class PerformanceEvaluator:
    """
    Evaluator calculating quantitative performance metrics from equity history and trade logs.
    """

    def __init__(self, risk_free_rate: float = 0.02, periods_per_year: int = 252) -> None:
        self.risk_free_rate = risk_free_rate
        self.periods_per_year = periods_per_year

    def evaluate(
        self,
        equity_series: pd.Series,
        trades: List[Trade],
        initial_capital: Decimal = Decimal("100000.00"),
    ) -> BacktestMetrics:
        """
        Evaluate full quantitative performance metrics.

        Args:
            equity_series: Time series of portfolio total equity values.
            trades: List of executed Trade entities.
            initial_capital: Starting portfolio equity.

        Returns:
            BacktestMetrics summary dataclass.
        """
        if equity_series.empty:
            final_eq = initial_capital
            tot_ret = Decimal("0.0")
        else:
            final_eq = Decimal(str(equity_series.iloc[-1]))
            tot_ret = (final_eq - initial_capital) / initial_capital

        # 1. Equity & Returns calculations
        daily_returns = equity_series.pct_change().dropna()

        if len(daily_returns) > 1:
            ann_ret = annualize_return(daily_returns, self.periods_per_year)
            sr = sharpe_ratio(daily_returns, self.risk_free_rate, self.periods_per_year)
            st_r = sortino_ratio(daily_returns, self.risk_free_rate, self.periods_per_year)
            mdd, _, _ = max_drawdown(daily_returns)

            cagr_val = Decimal(str(round(ann_ret, 6)))
            sharpe_val = Decimal(str(round(sr, 6)))
            sortino_val = Decimal(str(round(st_r, 6)))
            mdd_val = Decimal(str(round(mdd, 6)))

            calmar_val = (
                Decimal(str(round(abs(ann_ret / mdd), 6)))
                if mdd < 0
                else Decimal("0.0")
            )
        else:
            cagr_val = None
            sharpe_val = None
            sortino_val = None
            calmar_val = None
            mdd_val = Decimal("0.0")

        # 2. Trade statistics
        closed_trades = [t for t in trades if t.realized_pnl is not None]
        total_trades = len(closed_trades)
        winning_trades = len([t for t in closed_trades if t.realized_pnl > Decimal("0")])
        losing_trades = len([t for t in closed_trades if t.realized_pnl < Decimal("0")])

        win_rate_val = Decimal(str(round(winning_trades / total_trades, 6))) if total_trades > 0 else Decimal("0.0")

        gross_profits = sum((t.realized_pnl for t in closed_trades if t.realized_pnl > Decimal("0")), Decimal("0.0"))
        gross_losses = abs(sum((t.realized_pnl for t in closed_trades if t.realized_pnl < Decimal("0")), Decimal("0.0")))

        profit_factor_val = (
            Decimal(str(round(gross_profits / gross_losses, 6)))
            if gross_losses > Decimal("0")
            else (Decimal("999.0") if gross_profits > Decimal("0") else Decimal("0.0"))
        )

        avg_win = (gross_profits / winning_trades) if winning_trades > 0 else Decimal("0.0")
        avg_loss = (gross_losses / losing_trades) if losing_trades > 0 else Decimal("0.0")
        expectancy_val = (win_rate_val * avg_win) - ((Decimal("1.0") - win_rate_val) * avg_loss)

        return BacktestMetrics(
            initial_capital=initial_capital,
            final_equity=final_eq,
            total_return=tot_ret,
            cagr=cagr_val,
            sharpe_ratio=sharpe_val,
            sortino_ratio=sortino_val,
            calmar_ratio=calmar_val,
            max_drawdown=mdd_val,
            win_rate=win_rate_val,
            profit_factor=profit_factor_val,
            expectancy=expectancy_val,
            total_trades=total_trades,
            winning_trades=winning_trades,
            losing_trades=losing_trades,
        )


__all__ = [
    "BacktestMetrics",
    "PerformanceEvaluator",
]
