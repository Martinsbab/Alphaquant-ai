"""
AlphaQuant AI - Backtesting Execution Package

Exports for Execution Simulator, Fill Engine, Slippage Models, Spread Models,
Commission Models, Liquidity Models, Latency Models, Partial Fill Engine, Broker Simulator,
Swap Engine, Trading Sessions, and News Events Engine.
"""

from alphaquant.domain.services.backtesting.execution.broker_simulator import (
    BrokerPosition,
    BrokerSimulator,
    MarginAccountState,
)
from alphaquant.domain.services.backtesting.execution.commission_model import (
    AbstractCommissionModel,
    BrokerSpecificCommissionModel,
    CommissionEngine,
    FixedCommissionModel,
    FixedPerShareCommissionModel,
    MakerTakerCommissionModel,
    PercentageCommissionModel,
    PerLotCommissionModel,
)
from alphaquant.domain.services.backtesting.execution.execution_simulator import (
    ExecutionSimulator,
    FillTuple,
    SimulatedFill,
)
from alphaquant.domain.services.backtesting.execution.fill_engine import (
    FillEngine,
    OrderSide,
    OrderType,
    SimulatedOrder,
    TimeInForce,
)
from alphaquant.domain.services.backtesting.execution.latency_model import (
    AbstractLatencyModel,
    FixedLatencyModel,
    JitterLatencyModel,
)
from alphaquant.domain.services.backtesting.execution.liquidity_model import (
    AbstractLiquidityModel,
    OrderBook,
    OrderBookFill,
    OrderBookLevel,
    OrderBookLiquidityModel,
    VolumePercentageLiquidityModel,
)
from alphaquant.domain.services.backtesting.execution.news_event_engine import (
    NewsEvent,
    NewsEventEngine,
    NewsImpactLevel,
    NewsMicrostructureMultipliers,
)
from alphaquant.domain.services.backtesting.execution.partial_fill_engine import (
    PartialFillEngine,
)
from alphaquant.domain.services.backtesting.execution.slippage_model import (
    ATRBasedSlippageModel,
    AbstractSlippageModel,
    FixedSlippageModel,
    LiquidityAwareSlippageModel,
    PercentageSlippageModel,
    VolatilityAdjustedSlippageModel,
    VolumeShareSlippageModel,
)
from alphaquant.domain.services.backtesting.execution.spread_model import (
    AbstractSpreadModel,
    BrokerSpreadModel,
    DynamicSpreadModel,
    FixedSpreadModel,
    HistoricalSpreadModel,
    VolatileSpreadModel,
)
from alphaquant.domain.services.backtesting.execution.swap_engine import (
    AbstractSwapEngine,
    InterestRateDifferentialSwapModel,
    StandardSwapEngine,
    SwapCalculationResult,
    SwapRate,
)
from alphaquant.domain.services.backtesting.execution.trading_session import (
    MarketSession,
    SessionMicrostructureProfile,
    TradingSessionManager,
)

__all__ = [
    # Execution Simulator
    "ExecutionSimulator",
    "SimulatedFill",
    "FillTuple",
    # News Events Engine
    "NewsImpactLevel",
    "NewsEvent",
    "NewsMicrostructureMultipliers",
    "NewsEventEngine",
    # Trading Sessions
    "MarketSession",
    "SessionMicrostructureProfile",
    "TradingSessionManager",
    # Broker Simulator & Margin Engine
    "BrokerPosition",
    "MarginAccountState",
    "BrokerSimulator",
    # Swap & Overnight Financing Engine
    "SwapRate",
    "SwapCalculationResult",
    "AbstractSwapEngine",
    "StandardSwapEngine",
    "InterestRateDifferentialSwapModel",
    # Fill Engine
    "OrderType",
    "OrderSide",
    "TimeInForce",
    "SimulatedOrder",
    "FillEngine",
    # Slippage Models
    "AbstractSlippageModel",
    "FixedSlippageModel",
    "PercentageSlippageModel",
    "ATRBasedSlippageModel",
    "VolatilityAdjustedSlippageModel",
    "LiquidityAwareSlippageModel",
    "VolumeShareSlippageModel",
    # Spread Models
    "AbstractSpreadModel",
    "FixedSpreadModel",
    "HistoricalSpreadModel",
    "DynamicSpreadModel",
    "VolatileSpreadModel",
    "BrokerSpreadModel",
    # Commission Models
    "AbstractCommissionModel",
    "FixedCommissionModel",
    "FixedPerShareCommissionModel",
    "PercentageCommissionModel",
    "PerLotCommissionModel",
    "BrokerSpecificCommissionModel",
    "MakerTakerCommissionModel",
    "CommissionEngine",
    # Liquidity Models
    "AbstractLiquidityModel",
    "VolumePercentageLiquidityModel",
    "OrderBookLevel",
    "OrderBookFill",
    "OrderBook",
    "OrderBookLiquidityModel",
    # Latency Models
    "AbstractLatencyModel",
    "FixedLatencyModel",
    "JitterLatencyModel",
    # Partial Fill Engine
    "PartialFillEngine",
]
