"""
AlphaQuant AI - Sprint 12 Institutional Performance Analytics Engine

Computes 16 institutional performance metrics from equity history and trade logs:
1. CAGR
2. Sharpe Ratio
3. Sortino Ratio
4. Calmar Ratio
5. Profit Factor
6. Expectancy
7. Maximum Drawdown
8. Recovery Factor
9. Average Win
10. Average Loss
11. Average Holding Time (hours)
12. Max Consecutive Wins / Losses
13. Monthly Returns Table
14. Annual Returns Table
15. Trade PnL Distribution (quantiles, std, skew)
16. Equity Curve & Drawdown Series
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from decimal import Decimal
from typing import Any, Dict, List, Optional, Tuple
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
    """
    Complete Institutional Performance Metrics Dataclass.
    """

    initial_capital: Decimal
    final_equity: Decimal
    total_return: Decimal
    cagr: Optional[Decimal]
    sharpe_ratio: Optional[Decimal]
    sortino_ratio: Optional[Decimal]
    calmar_ratio: Optional[Decimal]
    max_drawdown: Optional[Decimal]
    recovery_factor: Optional[Decimal]
    win_rate: Optional[Decimal]
    profit_factor: Optional[Decimal]
    expectancy: Optional[Decimal]
    avg_win: Optional[Decimal]
    avg_loss: Optional[Decimal]
    avg_holding_time_hours: float
    max_consecutive_wins: int
    max_consecutive_losses: int
    total_trades: int
    winning_trades: int
    losing_trades: int
    monthly_returns: Dict[str, float] = field(default_factory=dict)
    annual_returns: Dict[str, float] = field(default_factory=dict)
    trade_pnl_distribution: Dict[str, float] = field(default_factory=dict)
    equity_series: Optional[pd.Series] = None
    drawdown_series: Optional[pd.Series] = None


class PerformanceEvaluator:
    """
    Institutional Performance Evaluator Engine calculating 16 performance pillars.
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
        Evaluate 16 quantitative performance metrics from equity time series and trade logs.
        """
        init_cap = Decimal(str(initial_capital))

        if equity_series is None or equity_series.empty:
            final_eq = init_cap
            tot_ret = Decimal("0.0")
            equity_s = pd.Series([float(init_cap)], index=[pd.Timestamp.now(timezone.utc)])
        else:
            equity_s = equity_series.sort_index()
            final_eq = Decimal(str(equity_s.iloc[-1]))
            tot_ret = (final_eq - init_cap) / init_cap

        # 1. Equity & Returns calculations
        daily_returns = equity_s.pct_change().dropna()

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

        # 2. Drawdown Series & Peak-to-Trough Dollar Drawdown
        cum_max = equity_s.cummax()
        dd_series = (equity_s - cum_max) / cum_max
        max_dollar_dd = float((cum_max - equity_s).max())

        net_profit = float(final_eq - init_cap)
        rec_factor_val = (
            Decimal(str(round(net_profit / max_dollar_dd, 4)))
            if max_dollar_dd > 0
            else Decimal("999.0")
        )

        # 3. Monthly & Annual Returns Tables
        monthly_rets: Dict[str, float] = {}
        annual_rets: Dict[str, float] = {}

        if len(equity_s) > 1 and isinstance(equity_s.index, pd.DatetimeIndex):
            m_resampled = equity_s.resample("ME").last().dropna()
            for i in range(len(m_resampled)):
                curr_val = m_resampled.iloc[i]
                prev_val = equity_s.iloc[0] if i == 0 else m_resampled.iloc[i - 1]
                m_ret = (curr_val - prev_val) / prev_val
                m_key = m_resampled.index[i].strftime("%Y-%m")
                monthly_rets[m_key] = round(float(m_ret), 4)

            y_resampled = equity_s.resample("YE").last().dropna()
            for i in range(len(y_resampled)):
                curr_val = y_resampled.iloc[i]
                prev_val = equity_s.iloc[0] if i == 0 else y_resampled.iloc[i - 1]
                y_ret = (curr_val - prev_val) / prev_val
                y_key = y_resampled.index[i].strftime("%Y")
                annual_rets[y_key] = round(float(y_ret), 4)

        # 4. Trade statistics & Streaks
        total_trades = len(trades)
        closed_trades = [t for t in trades if getattr(t, "realized_pnl", None) is not None]

        pnl_list: List[float] = []
        durations_hours: List[float] = []

        winning_trades = 0
        losing_trades = 0
        gross_profits = Decimal("0.0")
        gross_losses = Decimal("0.0")

        max_win_streak = 0
        max_loss_streak = 0
        curr_win_streak = 0
        curr_loss_streak = 0

        for t in closed_trades:
            pnl = t.realized_pnl
            if pnl is None:
                continue

            pnl_dec = pnl.amount if hasattr(pnl, "amount") else Decimal(str(pnl))
            pnl_float = float(pnl_dec)
            pnl_list.append(pnl_float)

            if pnl_dec > Decimal("0"):
                winning_trades += 1
                gross_profits += pnl_dec
                curr_win_streak += 1
                curr_loss_streak = 0
                if curr_win_streak > max_win_streak:
                    max_win_streak = curr_win_streak
            elif pnl_dec < Decimal("0"):
                losing_trades += 1
                gross_losses += abs(pnl_dec)
                curr_loss_streak += 1
                curr_win_streak = 0
                if curr_loss_streak > max_loss_streak:
                    max_loss_streak = curr_loss_streak

            # Holding duration calculation
            executed_at = getattr(t, "executed_at", None)
            created_at = getattr(t, "created_at", None)
            if executed_at and created_at and isinstance(executed_at, datetime) and isinstance(created_at, datetime):
                dur_secs = abs((executed_at - created_at).total_seconds())
                durations_hours.append(dur_secs / 3600.0)

        win_rate_val = Decimal(str(round(winning_trades / total_trades, 6))) if total_trades > 0 else Decimal("0.0")

        profit_factor_val = (
            Decimal(str(round(gross_profits / gross_losses, 6)))
            if gross_losses > Decimal("0")
            else (Decimal("999.0") if gross_profits > Decimal("0") else Decimal("0.0"))
        )

        avg_win_val = (gross_profits / winning_trades) if winning_trades > 0 else Decimal("0.0")
        avg_loss_val = (gross_losses / losing_trades) if losing_trades > 0 else Decimal("0.0")
        expectancy_val = (win_rate_val * avg_win_val) - ((Decimal("1.0") - win_rate_val) * avg_loss_val)
        avg_holding_h = float(np.mean(durations_hours)) if durations_hours else 0.0

        # 5. Trade PnL Distribution Quantiles
        pnl_dist: Dict[str, float] = {}
        if pnl_list:
            arr = np.array(pnl_list)
            pnl_dist = {
                "min": round(float(np.min(arr)), 2),
                "p25": round(float(np.percentile(arr, 25)), 2),
                "median": round(float(np.median(arr)), 2),
                "p75": round(float(np.percentile(arr, 75)), 2),
                "max": round(float(np.max(arr)), 2),
                "std": round(float(np.std(arr)), 2),
            }

        return BacktestMetrics(
            initial_capital=initial_capital,
            final_equity=final_eq,
            total_return=tot_ret,
            cagr=cagr_val,
            sharpe_ratio=sharpe_val,
            sortino_ratio=sortino_val,
            calmar_ratio=calmar_val,
            max_drawdown=mdd_val,
            recovery_factor=rec_factor_val,
            win_rate=win_rate_val,
            profit_factor=profit_factor_val,
            expectancy=expectancy_val,
            avg_win=avg_win_val,
            avg_loss=avg_loss_val,
            avg_holding_time_hours=round(avg_holding_h, 2),
            max_consecutive_wins=max_win_streak,
            max_consecutive_losses=max_loss_streak,
            total_trades=total_trades,
            winning_trades=winning_trades,
            losing_trades=losing_trades,
            monthly_returns=monthly_rets,
            annual_returns=annual_rets,
            trade_pnl_distribution=pnl_dist,
            equity_series=equity_s,
            drawdown_series=dd_series,
        )


__all__ = [
    "BacktestMetrics",
    "PerformanceEvaluator",
]
