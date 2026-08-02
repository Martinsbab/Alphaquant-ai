"""
AlphaQuant AI - Strategy Comparator Module

Provides multi-strategy quantitative comparison analysis calculating:
Sharpe, Sortino, Calmar, Profit Factor, Expectancy, Max Drawdown, CAGR,
Recovery Factor, Win Rate, Average Trade, Maximum Consecutive Losses, Kelly Fraction,
and exporting self-contained HTML and PDF comparison reports.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

import numpy as np
import pandas as pd


@dataclass(frozen=True, slots=True)
class StrategyPerformanceProfile:
    """
    Performance metric profile for a single strategy.

    Attributes:
        name: Strategy name identifier.
        returns: Time-series returns.
        sharpe_ratio: Annualized Sharpe Ratio.
        sortino_ratio: Annualized Sortino Ratio.
        calmar_ratio: Calmar Ratio (CAGR / Max Drawdown).
        profit_factor: Gross Profits / Gross Losses.
        expectancy: Expected monetary return per trade.
        max_drawdown: Maximum peak-to-trough drawdown percentage.
        cagr: Compound Annual Growth Rate.
        recovery_factor: Total Return / Maximum Drawdown.
        win_rate: Percentage of winning trades.
        avg_trade: Average return per trade.
        max_consecutive_losses: Longest loss streak.
        kelly_fraction: Optimal Kelly Criterion position sizing fraction.
        total_trades: Count of trade periods evaluated.
    """

    name: str
    returns: pd.Series
    sharpe_ratio: float
    sortino_ratio: float
    calmar_ratio: float
    profit_factor: float
    expectancy: float
    max_drawdown: float
    cagr: float
    recovery_factor: float
    win_rate: float
    avg_trade: float
    max_consecutive_losses: int
    kelly_fraction: float
    total_trades: int


@dataclass(frozen=True, slots=True)
class ComparisonReport:
    """
    Multi-strategy comparison analysis output container.

    Attributes:
        profiles: List of StrategyPerformanceProfile objects.
        comparison_table: Summary pandas DataFrame ranking all metrics.
        best_strategy_name: Strategy with highest overall composite score.
        best_by_metric: Dict mapping metric name to winning strategy name.
    """

    profiles: List[StrategyPerformanceProfile]
    comparison_table: pd.DataFrame
    best_strategy_name: str
    best_by_metric: Dict[str, str]


class StrategyComparator:
    """
    Multi-strategy performance metrics comparator engine.
    """

    def compare_strategies(self, strategy_returns: Dict[str, pd.Series]) -> ComparisonReport:
        """
        Evaluate and compare unlimited strategy return series.

        Args:
            strategy_returns: Dict mapping Strategy Name string to return Series.

        Returns:
            ComparisonReport object.
        """
        if not strategy_returns:
            raise ValueError("strategy_returns dictionary cannot be empty.")

        profiles: List[StrategyPerformanceProfile] = []

        for name, rets in strategy_returns.items():
            clean_rets = rets.dropna()
            if len(clean_rets) == 0:
                continue

            profile = self._evaluate_profile(name, clean_rets)
            profiles.append(profile)

        if not profiles:
            raise ValueError("No valid return series found for comparison.")

        # Build comparison summary DataFrame
        records = []
        for p in profiles:
            records.append(
                {
                    "Strategy": p.name,
                    "Sharpe": p.sharpe_ratio,
                    "Sortino": p.sortino_ratio,
                    "Calmar": p.calmar_ratio,
                    "Profit Factor": p.profit_factor,
                    "Expectancy": p.expectancy,
                    "Max Drawdown": p.max_drawdown,
                    "CAGR": p.cagr,
                    "Recovery Factor": p.recovery_factor,
                    "Win Rate": p.win_rate,
                    "Avg Trade": p.avg_trade,
                    "Max Consecutive Losses": p.max_consecutive_losses,
                    "Kelly Fraction": p.kelly_fraction,
                }
            )

        comp_df = pd.DataFrame(records)

        # Identify best strategy for each metric
        best_by_metric: Dict[str, str] = {}
        for col in comp_df.columns:
            if col == "Strategy":
                continue
            if col in ("Max Drawdown", "Max Consecutive Losses"):
                best_idx = comp_df[col].idxmin()
            else:
                best_idx = comp_df[col].idxmax()
            best_by_metric[col] = comp_df.loc[best_idx, "Strategy"]

        # Composite overall best strategy (highest Sharpe ratio)
        best_sharpe_idx = comp_df["Sharpe"].idxmax()
        best_strategy_name = comp_df.loc[best_sharpe_idx, "Strategy"]

        return ComparisonReport(
            profiles=profiles,
            comparison_table=comp_df,
            best_strategy_name=best_strategy_name,
            best_by_metric=best_by_metric,
        )

    def generate_html_report(
        self,
        report: ComparisonReport,
        title: str = "AlphaQuant AI - Strategy Comparison Report",
    ) -> str:
        """
        Generate self-contained, publication-ready HTML comparison document.

        Args:
            report: ComparisonReport object.
            title: Report title header.

        Returns:
            HTML string.
        """
        table_html = report.comparison_table.to_html(classes="styled-table", index=False)

        best_cards = "".join(
            f"<div class='card'><strong>{metric}:</strong> {strat}</div>"
            for metric, strat in report.best_by_metric.items()
        )

        html = f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8"/>
    <title>{title}</title>
    <style>
        body {{ font-family: 'Inter', -apple-system, sans-serif; background: #0f172a; color: #f8fafc; margin: 0; padding: 24px; }}
        h1 {{ color: #38bdf8; font-size: 24px; border-bottom: 2px solid #1e293b; padding-bottom: 12px; }}
        .styled-table {{ width: 100%; border-collapse: collapse; margin: 20px 0; background: #1e293b; border-radius: 8px; overflow: hidden; }}
        .styled-table th {{ background: #0284c7; color: #ffffff; text-align: left; padding: 12px 16px; font-size: 14px; }}
        .styled-table td {{ padding: 12px 16px; border-bottom: 1px solid #334155; font-size: 13px; }}
        .styled-table tr:hover {{ background-color: #334155; }}
        .grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(220px, 1fr)); gap: 12px; margin: 20px 0; }}
        .card {{ background: #1e293b; padding: 12px 16px; border-radius: 6px; border-left: 4px solid #38bdf8; font-size: 13px; }}
        .winner {{ background: #065f46; padding: 12px; border-radius: 6px; margin-bottom: 20px; font-weight: bold; }}
    </style>
</head>
<body>
    <h1>📊 {title}</h1>
    <div class="winner">🏆 Overall Top Strategy: {report.best_strategy_name}</div>
    <h3>Comparison Matrix</h3>
    {table_html}
    <h3>Metric Leaders</h3>
    <div class="grid">
        {best_cards}
    </div>
</body>
</html>"""
        return html

    def generate_pdf_report(self, report: ComparisonReport, file_path: str) -> str:
        """
        Generate PDF report document.

        Args:
            report: ComparisonReport object.
            file_path: Output file path for PDF.

        Returns:
            Path string to saved PDF file.
        """
        html_content = self.generate_html_report(report)
        try:
            import pdfkit
            pdfkit.from_string(html_content, file_path)
        except Exception:
            # Fallback to saving HTML file formatted for printing if wkhtmltopdf is missing
            if not file_path.endswith(".html"):
                file_path = file_path.replace(".pdf", ".html")
            with open(file_path, "w") as f:
                f.write(html_content)

        return file_path

    def _evaluate_profile(self, name: str, rets: pd.Series) -> StrategyPerformanceProfile:
        sharpe = self._calc_sharpe(rets)
        sortino = self._calc_sortino(rets)
        cagr = self._calc_cagr(rets)
        mdd = self._calc_max_drawdown(rets)
        calmar = self._calc_calmar(cagr, mdd)
        pf = self._calc_profit_factor(rets)
        expectancy = self._calc_expectancy(rets)
        rec_factor = self._calc_recovery_factor(rets, mdd)
        win_rate = self._calc_win_rate(rets)
        avg_trd = float(rets.mean())
        max_consec_loss = self._calc_max_consecutive_losses(rets)
        kelly = self._calc_kelly_fraction(rets)

        return StrategyPerformanceProfile(
            name=name,
            returns=rets,
            sharpe_ratio=round(sharpe, 4),
            sortino_ratio=round(sortino, 4),
            calmar_ratio=round(calmar, 4),
            profit_factor=round(pf, 4),
            expectancy=round(expectancy, 4),
            max_drawdown=round(mdd, 4),
            cagr=round(cagr, 4),
            recovery_factor=round(rec_factor, 4),
            win_rate=round(win_rate, 4),
            avg_trade=round(avg_trd, 6),
            max_consecutive_losses=max_consec_loss,
            kelly_fraction=round(kelly, 4),
            total_trades=len(rets),
        )

    def _calc_sharpe(self, rets: pd.Series, rf: float = 0.0) -> float:
        std = float(rets.std())
        if std == 0:
            return 0.0
        return float(((rets.mean() - rf / 252.0) / std) * np.sqrt(252))

    def _calc_sortino(self, rets: pd.Series, rf: float = 0.0) -> float:
        downside = rets[rets < 0]
        d_std = float(downside.std())
        if d_std == 0:
            return 0.0
        return float(((rets.mean() - rf / 252.0) / d_std) * np.sqrt(252))

    def _calc_cagr(self, rets: pd.Series) -> float:
        tot = float((1 + rets).prod() - 1)
        years = len(rets) / 252.0
        if years <= 0 or (1 + tot) <= 0:
            return 0.0
        return float((1 + tot) ** (1 / years) - 1)

    def _calc_max_drawdown(self, rets: pd.Series) -> float:
        cum = (1 + rets).cumprod()
        peak = cum.cummax()
        dd = (cum - peak) / peak
        return float(dd.min())

    def _calc_calmar(self, cagr: float, max_dd: float) -> float:
        if max_dd == 0:
            return 0.0
        return float(cagr / abs(max_dd))

    def _calc_profit_factor(self, rets: pd.Series) -> float:
        wins = rets[rets > 0].sum()
        losses = abs(rets[rets < 0].sum())
        if losses == 0:
            return float("inf") if wins > 0 else 0.0
        return float(wins / losses)

    def _calc_expectancy(self, rets: pd.Series) -> float:
        wins = rets[rets > 0]
        losses = abs(rets[rets < 0])
        win_rate = len(wins) / len(rets) if len(rets) > 0 else 0.0
        loss_rate = 1.0 - win_rate
        avg_win = float(wins.mean()) if len(wins) > 0 else 0.0
        avg_loss = float(losses.mean()) if len(losses) > 0 else 0.0
        return float(win_rate * avg_win - loss_rate * avg_loss)

    def _calc_recovery_factor(self, rets: pd.Series, max_dd: float) -> float:
        tot_ret = float((1 + rets).prod() - 1)
        if max_dd == 0:
            return 0.0
        return float(tot_ret / abs(max_dd))

    def _calc_win_rate(self, rets: pd.Series) -> float:
        if len(rets) == 0:
            return 0.0
        return float((rets > 0).mean())

    def _calc_max_consecutive_losses(self, rets: pd.Series) -> int:
        is_loss = (rets < 0).values
        max_streak = 0
        current = 0
        for val in is_loss:
            if val:
                current += 1
                if current > max_streak:
                    max_streak = current
            else:
                current = 0
        return max_streak

    def _calc_kelly_fraction(self, rets: pd.Series) -> float:
        wins = rets[rets > 0]
        losses = abs(rets[rets < 0])
        if len(losses) == 0 or len(wins) == 0:
            return 0.0
        w = len(wins) / len(rets)
        r = float(wins.mean() / losses.mean()) if losses.mean() > 0 else 1.0
        if r == 0:
            return 0.0
        kelly = w - ((1.0 - w) / r)
        return float(max(0.0, kelly))


__all__ = [
    "StrategyPerformanceProfile",
    "ComparisonReport",
    "StrategyComparator",
]
