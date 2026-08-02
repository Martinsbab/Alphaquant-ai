"""
Unit tests for Institutional Research Report Generator module.
"""

import os
from decimal import Decimal
import pytest
import pandas as pd
import numpy as np

from alphaquant.domain.services.research.report_generator import (
    ReportFormat,
    ResearchReportData,
    ResearchReportGenerator,
)


@pytest.fixture
def sample_report_data():
    dates = pd.date_range("2023-01-01", periods=50, freq="D")
    rng = np.random.default_rng(seed=42)

    rets = pd.Series(rng.normal(0.002, 0.01, 50), index=dates)
    cum_eq = (1 + rets).cumprod() * 100000.0
    peaks = cum_eq.cummax()
    dd = (cum_eq - peaks) / peaks

    monthly = pd.DataFrame(
        {
            "Jan": [0.02, 0.03],
            "Feb": [0.01, -0.01],
            "Mar": [0.04, 0.02],
        },
        index=[2023, 2024],
    )

    fi = pd.DataFrame(
        {
            "feature": ["RSI_14", "MACD_hist", "ATR_14"],
            "importance": [0.45, 0.35, 0.20],
        }
    )

    metrics = {
        "sharpe": 2.15,
        "cagr": 0.28,
        "max_drawdown": -0.09,
        "win_rate": 0.62,
        "profit_factor": 1.95,
        "expectancy": 0.0042,
    }

    return ResearchReportData(
        title="Trend Following Alpha Strategy",
        strategy_name="Momentum_V1",
        author="Principal Quant Engineer",
        metrics=metrics,
        equity_series=cum_eq,
        drawdown_series=dd,
        monthly_returns=monthly,
        trade_returns=rets,
        feature_importance=fi,
        robustness_score=88.5,
        recommendations=["Deploy with 2.0x target leverage.", "Monitor ADX regime filter."],
    )


def test_report_generator_html_and_markdown(sample_report_data, tmp_path):
    generator = ResearchReportGenerator()

    # Markdown export
    md_content = generator.generate_report(sample_report_data, ReportFormat.MARKDOWN)
    assert "# 📊 Trend Following Alpha Strategy" in md_content
    assert "Momentum_V1" in md_content
    assert "Robustness Score" in md_content

    # HTML export
    html_content = generator.generate_report(sample_report_data, ReportFormat.HTML)
    assert "<!DOCTYPE html>" in html_content
    assert "Sharpe Ratio" in html_content
    assert "2.15" in html_content

    # File export test
    pdf_out = str(tmp_path / "research_report.pdf")
    gen_path = generator.generate_report(sample_report_data, ReportFormat.PDF, pdf_out)
    assert os.path.exists(gen_path)
