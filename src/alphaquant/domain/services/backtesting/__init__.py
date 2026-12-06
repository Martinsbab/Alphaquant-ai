"""
AlphaQuant AI - Backtesting Package

Complete quantitative backtesting framework split into modular components:
- Portfolio tracking
- Order Manager
- Trade Manager
- Position Sizer
- Risk Manager
- Execution Simulator & Microstructure Models
- Performance Metrics Evaluator
- Reports Generator
"""

from alphaquant.domain.services.backtesting.execution import ExecutionSimulator
from alphaquant.domain.services.backtesting.order_manager import BacktestOrderManager
from alphaquant.domain.services.backtesting.performance_metrics import BacktestMetrics, PerformanceEvaluator
from alphaquant.domain.services.backtesting.portfolio import BacktestPortfolio
from alphaquant.domain.services.backtesting.position_sizer import PositionSizer, SizingModel
from alphaquant.domain.services.backtesting.reports import BacktestReporter
from alphaquant.domain.services.backtesting.risk_manager import BacktestRiskManager
from alphaquant.domain.services.backtesting.trade_manager import BacktestTradeManager

__all__ = [
    "BacktestPortfolio",
    "BacktestOrderManager",
    "BacktestTradeManager",
    "PositionSizer",
    "SizingModel",
    "BacktestRiskManager",
    "ExecutionSimulator",
    "PerformanceEvaluator",
    "BacktestMetrics",
    "BacktestReporter",
]
