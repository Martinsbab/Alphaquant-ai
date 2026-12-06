"""
AlphaQuant AI - Strategies Package

Exports all 8 Alpha Trading Strategies & MultiStrategyPortfolioManager.
"""

from alphaquant.strategies.multi_strategy import (
    BaseStrategy,
    BreakoutStrategy,
    EnsembleStrategy,
    MLOnlyStrategy,
    MeanReversionStrategy,
    MomentumStrategy,
    MultiStrategyPortfolioManager,
    SmartMoneyConceptsStrategy,
    StrategySignal,
    StrategyType,
    TrendFollowingStrategy,
    VolatilityStrategy,
)

__all__ = [
    "StrategyType",
    "StrategySignal",
    "BaseStrategy",
    "TrendFollowingStrategy",
    "MeanReversionStrategy",
    "BreakoutStrategy",
    "MomentumStrategy",
    "VolatilityStrategy",
    "SmartMoneyConceptsStrategy",
    "MLOnlyStrategy",
    "EnsembleStrategy",
    "MultiStrategyPortfolioManager",
]
