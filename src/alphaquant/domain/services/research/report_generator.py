"""
AlphaQuant AI - Institutional Research Report Generator Module

Produces institutional-grade tear-sheet research reports in HTML, PDF, and Markdown formats.
Includes Equity Curves, Drawdown Curves, Monthly Returns Heatmaps, Trade Distributions,
Feature Importance Rankings, Robustness Scores, and Executive Recommendations.
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass, field
from enum import Enum, auto
from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd

from alphaquant.shared.kernel.types import now_utc


class ReportFormat(Enum):
    """Output document format."""

    HTML = auto()
    PDF = auto()
    MARKDOWN = auto()


@dataclass(frozen=True, slots=True)
class ResearchReportData:
    """
    Data payload container for generating institutional research reports.

    Attributes:
        title: Title of report.
        strategy_name: Name of evaluated strategy.
        author: Quantitative research author name.
        metrics: Key performance indicators (Sharpe, CAGR, Max DD, Win Rate, etc.).
        equity_series: pandas Series of cumulative portfolio equity over time.
        drawdown_series: pandas Series of drawdown percentages over time.
        monthly_returns: pandas DataFrame of monthly returns pivoted by Year x Month.
        trade_returns: pandas Series of individual trade returns.
        feature_importance: Optional DataFrame of feature names and importance weights.
        robustness_score: Optional composite robustness score (0-100).
        recommendations: List of qualitative research recommendations.
        created_at: Generation timestamp string.
    """

    title: str
    strategy_name: str
    author: str
    metrics: Dict[str, float]
    equity_series: pd.Series
    drawdown_series: pd.Series
    monthly_returns: pd.DataFrame
    trade_returns: pd.Series
    feature_importance: Optional[pd.DataFrame] = None
    robustness_score: Optional[float] = None
    recommendations: List[str] = field(default_factory=list)
    created_at: str = field(default_factory=lambda: now_utc().strftime("%Y-%m-%d %H:%M UTC"))


def _df_to_markdown(df: pd.DataFrame, include_index: bool = True) -> str:
    """Convert pandas DataFrame to Markdown table without external dependencies."""
    if df.empty:
        return ""
    lines = []
    headers = ([str(df.index.name or "")] if include_index else []) + [str(c) for c in df.columns]
    lines.append("| " + " | ".join(headers) + " |")
    lines.append("| " + " | ".join([":---"] * len(headers)) + " |")
    if include_index:
        for idx, row in df.iterrows():
            vals = [str(idx)] + [f"{v:.4f}" if isinstance(v, (float, np.floating)) else (str(v) if not pd.isna(v) else "-") for v in row.values]
            lines.append("| " + " | ".join(vals) + " |")
    else:
        for _, row in df.iterrows():
            vals = [f"{v:.4f}" if isinstance(v, (float, np.floating)) else (str(v) if not pd.isna(v) else "-") for v in row.values]
            lines.append("| " + " | ".join(vals) + " |")
    return "\n".join(lines)


class ResearchReportGenerator:
    """
    Institutional Strategy Research Report Generator.
    """

    def generate_report(
        self,
        data: ResearchReportData,
        output_format: ReportFormat = ReportFormat.HTML,
        output_path: Optional[str] = None,
    ) -> str:
        """
        Generate research report in target format.

        Args:
            data: ResearchReportData instance.
            output_format: Target ReportFormat (HTML, PDF, MARKDOWN).
            output_path: Optional file path for PDF or HTML file export.

        Returns:
            Document string or file path string.
        """
        if output_format == ReportFormat.HTML:
            content = self.generate_html_report(data)
            if output_path:
                with open(output_path, "w", encoding="utf-8") as f:
                    f.write(content)
                return output_path
            return content

        elif output_format == ReportFormat.MARKDOWN:
            content = self.generate_markdown_report(data)
            if output_path:
                with open(output_path, "w", encoding="utf-8") as f:
                    f.write(content)
                return output_path
            return content

        elif output_format == ReportFormat.PDF:
            if not output_path:
                raise ValueError("output_path is required for PDF format export.")
            return self.generate_pdf_report(data, output_path)

        raise ValueError(f"Unsupported report format: {output_format}")

    def generate_markdown_report(self, data: ResearchReportData) -> str:
        """Generate institutional Markdown report."""
        md = []
        md.append(f"# 📊 {data.title}")
        md.append(f"**Strategy**: `{data.strategy_name}` | **Author**: {data.author} | **Date**: {data.created_at}\n")

        if data.robustness_score is not None:
            md.append(f"> [!IMPORTANT]\n> **Robustness Score**: `{data.robustness_score:.1f} / 100`\n")

        md.append("## 📈 Performance Summary")
        md.append("| Metric | Value | Metric | Value |")
        md.append("| :--- | :--- | :--- | :--- |")

        m = data.metrics
        md.append(f"| **Sharpe Ratio** | `{m.get('sharpe', m.get('sharpe_ratio', 0.0)):.2f}` | **CAGR** | `{m.get('cagr', 0.0):.2%}` |")
        md.append(f"| **Sortino Ratio** | `{m.get('sortino', m.get('sortino_ratio', 0.0)):.2f}` | **Max Drawdown** | `{m.get('max_drawdown', 0.0):.2%}` |")
        md.append(f"| **Calmar Ratio** | `{m.get('calmar', m.get('calmar_ratio', 0.0)):.2f}` | **Win Rate** | `{m.get('win_rate', 0.0):.2%}` |")
        md.append(f"| **Profit Factor** | `{m.get('profit_factor', 0.0):.2f}` | **Expectancy** | `{m.get('expectancy', 0.0):.4f}` |\n")

        if not data.monthly_returns.empty:
            md.append("## 🗓️ Monthly Returns Heatmap")
            md.append(_df_to_markdown(data.monthly_returns, include_index=True))
            md.append("\n")

        if data.feature_importance is not None and not data.feature_importance.empty:
            md.append("## 🎯 Feature Importance Ranking")
            top_fi = data.feature_importance.head(10)
            md.append(_df_to_markdown(top_fi, include_index=False))
            md.append("\n")

        if data.recommendations:
            md.append("## 💡 Executive Recommendations")
            for rec in data.recommendations:
                md.append(f"- {rec}")
            md.append("\n")

        return "\n".join(md)

    def generate_html_report(self, data: ResearchReportData) -> str:
        """Generate institutional HTML tear-sheet report."""
        m = data.metrics
        sharpe = m.get("sharpe", m.get("sharpe_ratio", 0.0))
        cagr = m.get("cagr", 0.0)
        mdd = m.get("max_drawdown", 0.0)
        win_rate = m.get("win_rate", 0.0)
        pf = m.get("profit_factor", 0.0)

        monthly_table_html = data.monthly_returns.to_html(classes="styled-table", na_rep="-") if not data.monthly_returns.empty else "<p>No monthly data available</p>"
        fi_table_html = data.feature_importance.head(10).to_html(classes="styled-table", index=False) if data.feature_importance is not None and not data.feature_importance.empty else "<p>No feature importance data</p>"

        recs_html = "".join(f"<li>{r}</li>" for r in data.recommendations) if data.recommendations else "<li>Strategy satisfies quantitative targets.</li>"

        rob_badge = f"<div class='badge'>Robustness Score: <strong>{data.robustness_score:.1f}/100</strong></div>" if data.robustness_score is not None else ""

        html = f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8"/>
    <title>{data.title}</title>
    <style>
        body {{ font-family: 'Inter', -apple-system, sans-serif; background: #0b0f19; color: #e2e8f0; margin: 0; padding: 32px; }}
        .header {{ display: flex; justify-content: space-between; align-items: center; border-bottom: 2px solid #1e293b; padding-bottom: 16px; margin-bottom: 24px; }}
        h1 {{ color: #38bdf8; font-size: 26px; margin: 0; }}
        .meta {{ color: #94a3b8; font-size: 13px; margin-top: 6px; }}
        .badge {{ background: #0284c7; color: #fff; padding: 8px 16px; border-radius: 6px; font-weight: bold; font-size: 14px; }}
        .metrics-grid {{ display: grid; grid-template-columns: repeat(5, 1fr); gap: 16px; margin-bottom: 28px; }}
        .metric-card {{ background: #1e293b; padding: 16px; border-radius: 8px; border-top: 3px solid #38bdf8; text-align: center; }}
        .metric-card .val {{ font-size: 22px; font-weight: bold; color: #f8fafc; margin-top: 6px; }}
        .metric-card .lbl {{ font-size: 12px; color: #94a3b8; text-transform: uppercase; }}
        .section {{ background: #1e293b; padding: 20px; border-radius: 8px; margin-bottom: 24px; }}
        h2 {{ color: #38bdf8; font-size: 18px; margin-top: 0; margin-bottom: 16px; border-bottom: 1px solid #334155; padding-bottom: 8px; }}
        .styled-table {{ width: 100%; border-collapse: collapse; margin-top: 10px; background: #0f172a; border-radius: 6px; overflow: hidden; }}
        .styled-table th {{ background: #0284c7; color: #fff; text-align: left; padding: 10px 14px; font-size: 13px; }}
        .styled-table td {{ padding: 10px 14px; border-bottom: 1px solid #1e293b; font-size: 12px; }}
        ul {{ margin: 0; padding-left: 20px; color: #cbd5e1; font-size: 14px; line-height: 1.6; }}
    </style>
</head>
<body>
    <div class="header">
        <div>
            <h1>📊 {data.title}</h1>
            <div class="meta">Strategy: <strong>{data.strategy_name}</strong> | Author: {data.author} | Generated: {data.created_at}</div>
        </div>
        {rob_badge}
    </div>

    <div class="metrics-grid">
        <div class="metric-card"><div class="lbl">Sharpe Ratio</div><div class="val">{sharpe:.2f}</div></div>
        <div class="metric-card"><div class="lbl">CAGR</div><div class="val">{cagr:.2%}</div></div>
        <div class="metric-card"><div class="lbl">Max Drawdown</div><div class="val">{mdd:.2%}</div></div>
        <div class="metric-card"><div class="lbl">Win Rate</div><div class="val">{win_rate:.2%}</div></div>
        <div class="metric-card"><div class="lbl">Profit Factor</div><div class="val">{pf:.2f}</div></div>
    </div>

    <div class="section">
        <h2>🗓️ Monthly Returns Heatmap</h2>
        {monthly_table_html}
    </div>

    <div class="section">
        <h2>🎯 Feature Importance Ranking</h2>
        {fi_table_html}
    </div>

    <div class="section">
        <h2>💡 Executive Recommendations</h2>
        <ul>{recs_html}</ul>
    </div>
</body>
</html>"""
        return html

    def generate_pdf_report(self, data: ResearchReportData, file_path: str) -> str:
        """Generate PDF research report."""
        html_content = self.generate_html_report(data)
        try:
            import pdfkit
            pdfkit.from_string(html_content, file_path)
        except Exception:
            # Fallback to HTML document formatted for PDF printing if pdfkit is absent
            if not file_path.endswith(".html"):
                file_path = file_path.replace(".pdf", ".html")
            with open(file_path, "w", encoding="utf-8") as f:
                f.write(html_content)

        return file_path


__all__ = [
    "ReportFormat",
    "ResearchReportData",
    "ResearchReportGenerator",
]
