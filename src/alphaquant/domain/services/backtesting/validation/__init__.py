"""
AlphaQuant AI - Backtesting Validation Subpackage

Exports for Data Leakage Detector, Overfitting Detector, Walk-Forward Validator,
Monte Carlo Validator, Market Regime Validator, Stress Testing Engine,
Forward Testing Drift Engine, and Validation Report Generator.
"""

from alphaquant.domain.services.backtesting.validation.forward_test import (
    ForwardTestEngine,
    ForwardTestValidationResult,
)
from alphaquant.domain.services.backtesting.validation.leakage_detector import (
    LeakageCheckResult,
    LeakageDetector,
)
from alphaquant.domain.services.backtesting.validation.monte_carlo_validator import (
    MonteCarloSimulationResult,
    MonteCarloValidator,
)
from alphaquant.domain.services.backtesting.validation.overfitting_detector import (
    OverfittingAuditResult,
    OverfittingDetector,
)
from alphaquant.domain.services.backtesting.validation.regime_validator import (
    MarketRegime,
    RegimePerformanceResult,
    RegimeValidationResult,
    RegimeValidator,
)
from alphaquant.domain.services.backtesting.validation.stress_test import (
    StressScenarioResult,
    StressTestResult,
    StressTester,
)
from alphaquant.domain.services.backtesting.validation.validation_report import (
    BacktestIntegrityCertificate,
    ValidationReportGenerator,
)
from alphaquant.domain.services.backtesting.validation.walk_forward_validator import (
    WalkForwardSliceResult,
    WalkForwardValidationResult,
    WalkForwardValidator,
)

__all__ = [
    # Leakage Detector
    "LeakageCheckResult",
    "LeakageDetector",
    # Overfitting Detector
    "OverfittingAuditResult",
    "OverfittingDetector",
    # Walk-Forward Validator
    "WalkForwardSliceResult",
    "WalkForwardValidationResult",
    "WalkForwardValidator",
    # Monte Carlo Validator
    "MonteCarloSimulationResult",
    "MonteCarloValidator",
    # Regime Validator
    "MarketRegime",
    "RegimePerformanceResult",
    "RegimeValidationResult",
    "RegimeValidator",
    # Stress Tester
    "StressScenarioResult",
    "StressTestResult",
    "StressTester",
    # Forward Test Engine
    "ForwardTestValidationResult",
    "ForwardTestEngine",
    # Validation Report Generator
    "BacktestIntegrityCertificate",
    "ValidationReportGenerator",
]
