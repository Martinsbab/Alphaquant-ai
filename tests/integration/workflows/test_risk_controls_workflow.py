"""
AlphaQuant AI - Integration Workflow 2: Risk Controls & Circuit Breakers (Scenarios 11-20)

Validates risk limits, margin utilization thresholds, daily loss limits,
Value at Risk (VaR), drawdown caps, and Emergency Kill Switch execution.
"""

from decimal import Decimal
import pytest

from alphaquant.domain.entities.portfolio import Portfolio
from alphaquant.domain.entities.position import Position
from alphaquant.shared.kernel.types import Currency, Money, OrderSide, Symbol
from alphaquant.trading.risk.controls import RiskControlEngine, RiskControlConfig


# Scenario 11: Risk Engine Configuration & Initialization
def test_scenario_11_risk_engine_init():
    config = RiskControlConfig(
        max_gross_leverage=5.0,
        max_daily_loss_limit=5000.0,
        max_drawdown_limit=0.15,
        kill_switch_enabled=True,
    )
    engine = RiskControlEngine(config=config)
    assert engine.config.max_gross_leverage == 5.0
    assert engine.is_kill_switch_engaged() is False


# Scenario 12: Gross Leverage Limits Enforcement (Pass)
def test_scenario_12_leverage_limit_pass():
    engine = RiskControlEngine()
    passed, reason = engine.check_leverage(
        total_equity=100000.0,
        total_position_exposure=250000.0, # 2.5x leverage
    )
    assert passed is True
    assert reason == ""


# Scenario 13: Gross Leverage Limits Enforcement (Breach Rejection)
def test_scenario_13_leverage_limit_breach():
    config = RiskControlConfig(max_gross_leverage=3.0)
    engine = RiskControlEngine(config=config)
    passed, reason = engine.check_leverage(
        total_equity=100000.0,
        total_position_exposure=450000.0, # 4.5x leverage (exceeds 3.0x limit)
    )
    assert passed is False
    assert "Leverage breach" in reason


# Scenario 14: Daily Loss Limit Enforcement (Pass)
def test_scenario_14_daily_loss_pass():
    config = RiskControlConfig(max_daily_loss_limit=5000.0)
    engine = RiskControlEngine(config=config)
    passed, reason = engine.check_daily_loss(current_daily_pnl=-2500.0)
    assert passed is True


# Scenario 15: Daily Loss Limit Enforcement (Circuit Breaker Triggered)
def test_scenario_15_daily_loss_circuit_breaker():
    config = RiskControlConfig(max_daily_loss_limit=5000.0)
    engine = RiskControlEngine(config=config)
    passed, reason = engine.check_daily_loss(current_daily_pnl=-5500.0)
    assert passed is False
    assert "Daily loss limit breached" in reason


# Scenario 16: Max Peak-to-Trough Drawdown Limit
def test_scenario_16_max_drawdown_limit():
    config = RiskControlConfig(max_drawdown_limit=0.10)
    engine = RiskControlEngine(config=config)
    passed, reason = engine.check_drawdown(peak_equity=100000.0, current_equity=88000.0) # 12% DD
    assert passed is False
    assert "Drawdown limit breached" in reason


# Scenario 17: Single Position Size Allocation Cap
def test_scenario_17_single_position_size_cap():
    config = RiskControlConfig(max_position_size_pct=0.20) # Max 20%
    engine = RiskControlEngine(config=config)
    passed, reason = engine.check_position_size(
        portfolio_equity=100000.0,
        proposed_position_value=25000.0, # 25% (exceeds 20% cap)
    )
    assert passed is False
    assert "Position size cap exceeded" in reason


# Scenario 18: 95% Parametric Value at Risk (VaR) Calculation
def test_scenario_18_value_at_risk_calculation():
    engine = RiskControlEngine()
    var_dollar = engine.calculate_var_95(portfolio_value=100000.0, daily_volatility=0.015)
    # VaR 95% = 1.645 * 0.015 * 100000 = $2,467.50
    assert 2400.0 <= var_dollar <= 2500.0


# Scenario 19: Emergency Kill Switch Engagement
def test_scenario_19_engage_kill_switch():
    engine = RiskControlEngine()
    assert engine.is_kill_switch_engaged() is False

    engine.engage_kill_switch("Manual Risk Desk Intervention")
    assert engine.is_kill_switch_engaged() is True

    # Any new trade pre-check must be rejected when kill switch is engaged
    passed, reason = engine.validate_trade(
        total_equity=100000.0,
        total_position_exposure=10000.0,
        current_daily_pnl=0.0,
        proposed_position_value=5000.0,
    )
    assert passed is False
    assert "KILL SWITCH ENGAGED" in reason


# Scenario 20: Emergency Kill Switch Disarmament
def test_scenario_20_disarm_kill_switch():
    engine = RiskControlEngine()
    engine.engage_kill_switch("Test Emergency")
    assert engine.is_kill_switch_engaged() is True

    engine.disarm_kill_switch("Risk Manager Approval")
    assert engine.is_kill_switch_engaged() is False
