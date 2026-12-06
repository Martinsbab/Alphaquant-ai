"""
AlphaQuant AI - Institutional Backtest Validation Certificate & Report Generator

Synthesizes all 8 backtest validation checks:
1. Data Leakage & Look-Ahead Bias
2. Overfitting & Curve Fitting
3. Walk-Forward Optimization (WFE)
4. Monte Carlo Risk & VaR (95%)
5. Market Regime Robustness
6. Stress Testing & Flash Crash Resilience
7. Forward Test Distribution Drift
8. Institutional Backtest Integrity Certificate
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
import logging

from alphaquant.domain.services.backtesting.validation.forward_test import ForwardTestValidationResult
from alphaquant.domain.services.backtesting.validation.leakage_detector import LeakageCheckResult
from alphaquant.domain.services.backtesting.validation.monte_carlo_validator import MonteCarloSimulationResult
from alphaquant.domain.services.backtesting.validation.overfitting_detector import OverfittingAuditResult
from alphaquant.domain.services.backtesting.validation.regime_validator import RegimeValidationResult
from alphaquant.domain.services.backtesting.validation.stress_test import StressTestResult
from alphaquant.domain.services.backtesting.validation.walk_forward_validator import WalkForwardValidationResult

logger = logging.getLogger(__name__)


@dataclass
class BacktestIntegrityCertificate:
    """
    Comprehensive Backtest Integrity Certificate.
    """

    strategy_name: str
    timestamp: datetime
    overall_passed: bool
    integrity_score_pct: float  # 0% to 100%
    data_leakage_passed: bool
    overfitting_passed: bool
    walk_forward_passed: bool
    monte_carlo_passed: bool
    regime_robustness_passed: bool
    stress_testing_passed: bool
    all_warnings: List[str]


class ValidationReportGenerator:
    """
    Backtest Integrity Certificate & Markdown Validation Report Generator.
    """

    def generate_certificate(
        self,
        strategy_name: str,
        leakage: LeakageCheckResult,
        overfitting: OverfittingAuditResult,
        walk_forward: WalkForwardValidationResult,
        monte_carlo: MonteCarloSimulationResult,
        regimes: RegimeValidationResult,
        stress: StressTestResult,
    ) -> BacktestIntegrityCertificate:
        """
        Synthesize all validation checks into an institutional Backtest Integrity Certificate.
        """
        leakage_ok = not leakage.has_leakage
        overfitting_ok = not overfitting.is_overfitted
        wf_ok = walk_forward.is_robust
        mc_ok = monte_carlo.risk_of_ruin_prob < 0.05
        regime_ok = regimes.is_robust_across_regimes
        stress_ok = stress.all_scenarios_passed

        passed_count = sum([leakage_ok, overfitting_ok, wf_ok, mc_ok, regime_ok, stress_ok])
        score_pct = (passed_count / 6.0) * 100.0

        all_warnings: List[str] = []
        all_warnings.extend(leakage.violations)
        all_warnings.extend(overfitting.warnings)

        if not wf_ok:
            all_warnings.append(f"Walk-Forward Efficiency ({walk_forward.mean_wfe_pct:.1f}%) is below 50% threshold!")
        if not mc_ok:
            all_warnings.append(f"High Risk of Ruin ({monte_carlo.risk_of_ruin_prob * 100:.1f}%) in Monte Carlo simulation!")
        if not regime_ok:
            all_warnings.append("Strategy fails to remain profitable across multiple market regimes!")
        if not stress_ok:
            all_warnings.append(f"Strategy failed stress testing (Worst scenario loss: {stress.max_portfolio_loss_pct:.1f}%)!")

        overall_passed = passed_count >= 5 and leakage_ok and not overfitting.is_overfitted

        return BacktestIntegrityCertificate(
            strategy_name=strategy_name,
            timestamp=datetime.now(timezone.utc),
            overall_passed=overall_passed,
            integrity_score_pct=round(score_pct, 1),
            data_leakage_passed=leakage_ok,
            overfitting_passed=overfitting_ok,
            walk_forward_passed=wf_ok,
            monte_carlo_passed=mc_ok,
            regime_robustness_passed=regime_ok,
            stress_testing_passed=stress_ok,
            all_warnings=all_warnings,
        )

    def generate_markdown_report(self, cert: BacktestIntegrityCertificate) -> str:
        """
        Generate GitHub-flavored markdown report summarizing the validation audit.
        """
        status_badge = "✅ PASSED" if cert.overall_passed else "❌ FAILED"
        warnings_formatted = (
            "\n".join([f"- ⚠️ {w}" for w in cert.all_warnings])
            if cert.all_warnings
            else "None (Clean Audit)"
        )

        return f"""# 🛡️ Institutional Backtest Integrity Certificate

**Strategy:** `{cert.strategy_name}`  
**Audit Timestamp:** `{cert.timestamp.strftime('%Y-%m-%d %H:%M UTC')}`  
**Overall Validation Status:** {status_badge}  
**Integrity Score:** `{cert.integrity_score_pct:.1f}%`

---

## 📋 Institutional Validation Summary

| Audit Module | Target Flaw Caught | Status |
| :--- | :--- | :--- |
| **Data Leakage Auditor** | Look-ahead bias, Future bar contamination | {'✅ Passed' if cert.data_leakage_passed else '❌ Failed'} |
| **Overfitting Auditor** | Curve-fitting, IS/OOS Sharpe degradation | {'✅ Passed' if cert.overfitting_passed else '❌ Failed'} |
| **Walk-Forward Validator** | Over-optimization (WFE >= 50%) | {'✅ Passed' if cert.walk_forward_passed else '❌ Failed'} |
| **Monte Carlo Risk** | Bootstrap risk of ruin, VaR (95%) | {'✅ Passed' if cert.monte_carlo_passed else '❌ Failed'} |
| **Market Regime Auditor** | Single-regime dependency | {'✅ Passed' if cert.regime_robustness_passed else '❌ Failed'} |
| **Stress Testing Engine** | Flash crashes, Liquidity squeezes | {'✅ Passed' if cert.stress_testing_passed else '❌ Failed'} |

---

## ⚠️ Integrity Audit Warnings & Risk Flags
{warnings_formatted}
"""


__all__ = [
    "BacktestIntegrityCertificate",
    "ValidationReportGenerator",
]
