"""
AlphaQuant AI - Automated Validation Report Generator

Generates executive Markdown and JSON validation reports summarizing Walk-Forward,
Monte Carlo, Parameter Sensitivity, Stress Testing, and Overfitting results.
Enforces gatekeeping exit criteria prior to paper trading deployment.
"""

from __future__ import annotations

import json
from typing import Dict, Any
from alphaquant.validation.models import ValidationResult, ValidationStatus


class ValidationReportGenerator:
    """
    Validation Laboratory Automated Report Generator.
    """

    @staticmethod
    def generate_markdown(result: ValidationResult) -> str:
        """
        Generates a human-readable Markdown validation summary.
        """
        status_icon = "✅ PASSED" if result.passed else "❌ FAILED"
        md = []
        md.append(f"# 🧪 AlphaQuant AI - Strategy Validation Report")
        md.append(f"**Strategy ID:** `{result.strategy_id}`  ")
        md.append(f"**Timestamp:** `{result.timestamp}`  ")
        md.append(f"**Overall Status:** `{status_icon}`  ")
        md.append(f"\n---")

        if result.summary_reasons:
            md.append("### ⚠️ Validation Notes & Warnings")
            for r in result.summary_reasons:
                md.append(f"- {r}")
            md.append("")

        if result.walk_forward:
            wf = result.walk_forward
            wf_icon = "✅" if wf.passed else "❌"
            md.append(f"### {wf_icon} 1. Walk-Forward Validation")
            md.append(f"- **IS Sharpe (Mean):** {wf.is_sharpe_mean}")
            md.append(f"- **OOS Sharpe (Mean):** {wf.oos_sharpe_mean}")
            md.append(f"- **Walk-Forward Efficiency (WFE):** {wf.walk_forward_efficiency * 100:.1f}%")
            md.append(f"- **Windows Evaluated:** {wf.num_windows}")
            md.append("")

        if result.monte_carlo:
            mc = result.monte_carlo
            mc_icon = "✅" if mc.passed else "❌"
            md.append(f"### {mc_icon} 2. Monte Carlo Resampling")
            md.append(f"- **Median Sharpe:** {mc.median_sharpe}")
            md.append(f"- **95th Percentile Max Drawdown:** {mc.drawdown_95_percentile * 100:.2f}%")
            md.append(f"- **5th Percentile Return:** {mc.return_5_percentile * 100:.2f}%")
            md.append(f"- **Risk of Ruin (>50% DD):** {mc.ruin_probability * 100:.2f}%")
            md.append("")

        if result.sensitivity:
            sens = result.sensitivity
            sens_icon = "✅" if sens.passed else "❌"
            md.append(f"### {sens_icon} 3. Parameter Sensitivity")
            md.append(f"- **Baseline Sharpe:** {sens.baseline_sharpe}")
            md.append(f"- **Neighbor Mean Sharpe:** {sens.neighbor_mean_sharpe}")
            md.append(f"- **Max Performance Drop:** {sens.max_degradation * 100:.1f}%")
            md.append(f"- **Stability Index:** {sens.parameter_stability_index * 100:.1f}%")
            md.append("")

        if result.stress_test:
            st = result.stress_test
            st_icon = "✅" if st.passed else "❌"
            md.append(f"### {st_icon} 4. Stress & Regime Testing")
            md.append(f"- **Baseline Sharpe:** {st.baseline_sharpe}")
            md.append(f"- **Worst Regime Sharpe:** {st.worst_regime_sharpe}")
            md.append(f"- **Regime Stability Score:** {st.regime_stability_score * 100:.1f}%")
            md.append("")

        if result.overfitting:
            of = result.overfitting
            of_icon = "✅" if of.passed else "❌"
            md.append(f"### {of_icon} 5. Overfitting & Data Leakage")
            md.append(f"- **Deflated Sharpe Ratio (DSR Confidence):** {of.deflated_sharpe_ratio * 100:.1f}%")
            md.append(f"- **Probability of Overfitting (PBO):** {of.pbo_probability * 100:.1f}%")
            md.append(f"- **Data Leakage Detected:** {'YES (CRITICAL)' if of.data_leakage_detected else 'NO'}")
            md.append("")

        md.append("### 🚦 Exit Criterion Gatekeeper Decision")
        if result.passed:
            md.append("> **APPROVED FOR PAPER TRADING**: Strategy has passed all validation hurdles.")
        else:
            md.append("> **REJECTED FOR PAPER TRADING**: Strategy failed one or more mandatory validation thresholds.")

        return "\n".join(md)

    @staticmethod
    def generate_json(result: ValidationResult) -> str:
        """
        Serializes validation results to a structured JSON string.
        """
        def default_serializer(o: Any) -> Any:
            if hasattr(o, "__dict__"):
                return o.__dict__
            return str(o)

        return json.dumps(result, default=default_serializer, indent=2)
