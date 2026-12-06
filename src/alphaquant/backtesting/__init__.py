"""
AlphaQuant AI - Top-level Backtesting Package Alias & 8-Stage Architecture Pipeline
"""

from alphaquant.domain.services.backtesting import (
    BacktestMetrics,
    BacktestOrderManager,
    BacktestPortfolio,
    BacktestReporter,
    BacktestRiskManager,
    BacktestTradeManager,
    ExecutionSimulator,
    PerformanceEvaluator,
    PositionSizer,
    SizingModel,
)
from alphaquant.backtesting.pipeline import (
    InstitutionalBacktestPipeline,
    Stage1MarketDataEngine,
    Stage2StrategyEngine,
    Stage3RiskEngine,
    Stage4OrderGeneration,
    Stage5ExecutionSimulator,
    Stage6BrokerSimulator,
    Stage7PortfolioTracker,
    Stage8PerformanceAnalytics,
)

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
    # 8-Stage Architecture Pipeline
    "InstitutionalBacktestPipeline",
    "Stage1MarketDataEngine",
    "Stage2StrategyEngine",
    "Stage3RiskEngine",
    "Stage4OrderGeneration",
    "Stage5ExecutionSimulator",
    "Stage6BrokerSimulator",
    "Stage7PortfolioTracker",
    "Stage8PerformanceAnalytics",
]
