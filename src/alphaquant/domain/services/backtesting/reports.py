"""
AlphaQuant AI - Backtesting Reports Generator

Generates structured performance summaries, markdown backtest reports, and BacktestResult ORM entities.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from decimal import Decimal
from typing import Dict, List, Optional
import logging

from alphaquant.domain.entities.trade import Trade
from alphaquant.domain.services.backtesting.performance_metrics import BacktestMetrics
from alphaquant.infrastructure.persistence.database.market_data_models import BacktestResult

logger = logging.getLogger(__name__)


class BacktestReporter:
    """
    Report generator for backtest simulation results.
    """

    def generate_summary_dict(self, metrics: BacktestMetrics) -> Dict[str, str | float | int]:
        """Convert BacktestMetrics dataclass to dictionary summary."""
        return {
            "initial_capital": float(metrics.initial_capital),
            "final_equity": float(metrics.final_equity),
            "total_return": float(metrics.total_return),
            "cagr": float(metrics.cagr) if metrics.cagr is not None else 0.0,
            "sharpe_ratio": float(metrics.sharpe_ratio) if metrics.sharpe_ratio is not None else 0.0,
            "sortino_ratio": float(metrics.sortino_ratio) if metrics.sortino_ratio is not None else 0.0,
            "calmar_ratio": float(metrics.calmar_ratio) if metrics.calmar_ratio is not None else 0.0,
            "max_drawdown": float(metrics.max_drawdown) if metrics.max_drawdown is not None else 0.0,
            "win_rate": float(metrics.win_rate) if metrics.win_rate is not None else 0.0,
            "profit_factor": float(metrics.profit_factor) if metrics.profit_factor is not None else 0.0,
            "expectancy": float(metrics.expectancy) if metrics.expectancy is not None else 0.0,
            "total_trades": metrics.total_trades,
            "winning_trades": metrics.winning_trades,
            "losing_trades": metrics.losing_trades,
        }

    def generate_markdown_report(self, run_name: str, metrics: BacktestMetrics) -> str:
        """Generate GitHub-flavored markdown report summarizing backtest results."""
        summary = self.generate_summary_dict(metrics)
        return f"""# Backtest Report: {run_name}

## Performance Summary

| Metric | Value |
| :--- | :--- |
| **Initial Capital** | ${summary['initial_capital']:,.2f} |
| **Final Equity** | ${summary['final_equity']:,.2f} |
| **Total Return** | {summary['total_return'] * 100:.2f}% |
| **CAGR** | {summary['cagr'] * 100:.2f}% |
| **Sharpe Ratio** | {summary['sharpe_ratio']:.2f} |
| **Sortino Ratio** | {summary['sortino_ratio']:.2f} |
| **Calmar Ratio** | {summary['calmar_ratio']:.2f} |
| **Max Drawdown** | {summary['max_drawdown'] * 100:.2f}% |
| **Win Rate** | {summary['win_rate'] * 100:.2f}% |
| **Profit Factor** | {summary['profit_factor']:.2f} |
| **Total Trades** | {summary['total_trades']} ({summary['winning_trades']} Wins / {summary['losing_trades']} Losses) |
"""

    def build_orm_result(
        self,
        strategy_id: str,
        run_name: str,
        start_date: datetime,
        end_date: datetime,
        metrics: BacktestMetrics,
        feature_dataset_id: Optional[str] = None,
    ) -> BacktestResult:
        """
        Build BacktestResult ORM entity ready for database persistence.

        Args:
            strategy_id: Strategy UUID.
            run_name: Backtest run identifier.
            start_date: Simulation start timestamp.
            end_date: Simulation end timestamp.
            metrics: BacktestMetrics dataclass.
            feature_dataset_id: Optional FeatureDataset UUID.

        Returns:
            BacktestResult ORM model instance.
        """
        summary_dict = self.generate_summary_dict(metrics)
        return BacktestResult(
            strategy_id=strategy_id,
            feature_dataset_id=feature_dataset_id,
            run_name=run_name,
            start_date=start_date,
            end_date=end_date,
            initial_capital=metrics.initial_capital,
            final_equity=metrics.final_equity,
            total_return=metrics.total_return,
            cagr=metrics.cagr,
            sharpe_ratio=metrics.sharpe_ratio,
            sortino_ratio=metrics.sortino_ratio,
            max_drawdown=metrics.max_drawdown,
            win_rate=metrics.win_rate,
            profit_factor=metrics.profit_factor,
            total_trades=metrics.total_trades,
            metrics_json=json.dumps(summary_dict),
        )


__all__ = ["BacktestReporter"]
