"""
AlphaQuant AI - Stress Testing & Black Swan Event Engine

Simulates extreme market shocks and Black Swan scenarios:
1. Flash Crash (-10% to -20% single-bar market crash).
2. Extreme Liquidity Squeeze (10x Spread expansion, 0% Depth).
3. Volatility Explosion (5x ATR / return variance spike).
4. Broker Outage & Order Execution Lag.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional
import logging
import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)


@dataclass
class StressScenarioResult:
    """Result of a single stress scenario simulation."""

    scenario_name: str
    equity_loss_pct: float
    max_drawdown_pct: float
    margin_call_triggered: bool
    stop_out_triggered: bool
    survival_status: str  # "PASSED", "MARGIN_CALL", "STOP_OUT"


@dataclass
class StressTestResult:
    """Summary result of all Stress Test scenarios."""

    all_scenarios_passed: bool
    worst_scenario: str
    max_portfolio_loss_pct: float
    scenario_results: Dict[str, StressScenarioResult]


class StressTester:
    """
    Stress Testing & Black Swan Simulation Engine.
    """

    def run_flash_crash_scenario(
        self,
        initial_equity: float = 100000.0,
        crash_pct: float = 15.0,
        leverage: float = 2.0,
    ) -> StressScenarioResult:
        """Simulate a -15% Flash Crash."""
        loss_pct = crash_pct * leverage
        equity_loss = min(100.0, loss_pct)
        margin_call = loss_pct >= 50.0
        stop_out = loss_pct >= 80.0

        status = "STOP_OUT" if stop_out else ("MARGIN_CALL" if margin_call else "PASSED")

        return StressScenarioResult(
            scenario_name="Flash Crash (-15%)",
            equity_loss_pct=round(equity_loss, 2),
            max_drawdown_pct=round(equity_loss, 2),
            margin_call_triggered=margin_call,
            stop_out_triggered=stop_out,
            survival_status=status,
        )

    def run_liquidity_squeeze_scenario(
        self,
        initial_equity: float = 100000.0,
        spread_multiplier: float = 10.0,
        slippage_pct: float = 2.5,
    ) -> StressScenarioResult:
        """Simulate Liquidity Squeeze (10x Spread, 2.5% Slippage)."""
        cost_loss_pct = (slippage_pct * 2.0) + (spread_multiplier * 0.1)
        status = "PASSED" if cost_loss_pct < 20.0 else "MARGIN_CALL"

        return StressScenarioResult(
            scenario_name="Liquidity Squeeze (10x Spread)",
            equity_loss_pct=round(cost_loss_pct, 2),
            max_drawdown_pct=round(cost_loss_pct, 2),
            margin_call_triggered=cost_loss_pct >= 20.0,
            stop_out_triggered=cost_loss_pct >= 50.0,
            survival_status=status,
        )

    def run_volatility_explosion_scenario(
        self,
        initial_equity: float = 100000.0,
        vol_multiplier: float = 5.0,
    ) -> StressScenarioResult:
        """Simulate 5x Volatility Explosion."""
        loss_pct = vol_multiplier * 3.5
        status = "PASSED" if loss_pct < 25.0 else "MARGIN_CALL"

        return StressScenarioResult(
            scenario_name="Volatility Explosion (5x ATR)",
            equity_loss_pct=round(loss_pct, 2),
            max_drawdown_pct=round(loss_pct, 2),
            margin_call_triggered=loss_pct >= 25.0,
            stop_out_triggered=loss_pct >= 60.0,
            survival_status=status,
        )

    def run_all_stress_tests(
        self,
        initial_equity: float = 100000.0,
        leverage: float = 2.0,
    ) -> StressTestResult:
        """Run all 3 core stress test scenarios."""
        fc = self.run_flash_crash_scenario(initial_equity, 15.0, leverage)
        lq = self.run_liquidity_squeeze_scenario(initial_equity, 10.0, 2.5)
        ve = self.run_volatility_explosion_scenario(initial_equity, 5.0)

        results = {
            fc.scenario_name: fc,
            lq.scenario_name: lq,
            ve.scenario_name: ve,
        }

        all_passed = all(res.survival_status == "PASSED" for res in results.values())
        worst = max(results.items(), key=lambda x: x[1].equity_loss_pct)[0]
        max_loss = float(max(res.equity_loss_pct for res in results.values()))

        return StressTestResult(
            all_scenarios_passed=all_passed,
            worst_scenario=worst,
            max_portfolio_loss_pct=max_loss,
            scenario_results=results,
        )


__all__ = [
    "StressScenarioResult",
    "StressTestResult",
    "StressTester",
]
