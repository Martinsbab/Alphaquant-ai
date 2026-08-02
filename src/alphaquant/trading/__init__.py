"""
AlphaQuant AI - Trading Engine Package

Exports for broker interfaces, signal generators, trade validators,
portfolio managers, execution engines, risk controls, paper broker, live engine,
and decision engine pipeline.
"""

from alphaquant.trading.broker import (
    AbstractBroker,
    AccountBalance,
    BrokerOrderResponse,
    ExecutionReport,
    OrderBookSnapshot,
)
from alphaquant.trading.decision import (
    AggregatedSignal,
    ConfidenceScore,
    ConfidenceScorer,
    ConflictResolver,
    DecisionAction,
    DecisionEngine,
    ExecutionDecision,
    ExecutionUrgency,
    MarketContext,
    MarketContextEvaluator,
    ResolvedConflict,
    RiskContext,
    RiskContextEvaluator,
    SignalAggregator,
    SignalInput,
)
from alphaquant.trading.execution import (
    DirectExecutionStrategy,
    ExecutionEngine,
    TWAPExecutionStrategy,
)
from alphaquant.trading.live import (
    LiveEngineConfig,
    LiveTradingEngine,
)
from alphaquant.trading.paper import (
    FixedSlippageModel,
    PaperBroker,
    SlippageModel,
)
from alphaquant.trading.portfolio import (
    PortfolioManager,
    PortfolioMetrics,
)
from alphaquant.trading.risk import (
    EngineRiskState,
    KillSwitch,
    LeverageLimitRule,
    MaxDrawdownRule,
    PositionLimitRule,
    RiskControls,
    RiskEvaluationResult,
)
from alphaquant.trading.signals import (
    BaseSignalRule,
    CompositeSignalRule,
    SignalGenerator,
    TechnicalSignalRule,
)
from alphaquant.trading.validation import (
    AccountCashRule,
    AssetSpecificationRule,
    OrderInvariantRule,
    TradeValidator,
    ValidationResult,
)

__all__ = [
    # Broker
    "AbstractBroker",
    "AccountBalance",
    "BrokerOrderResponse",
    "ExecutionReport",
    "OrderBookSnapshot",
    # Signals
    "BaseSignalRule",
    "TechnicalSignalRule",
    "CompositeSignalRule",
    "SignalGenerator",
    # Validation & Risk
    "OrderInvariantRule",
    "AssetSpecificationRule",
    "AccountCashRule",
    "TradeValidator",
    "ValidationResult",
    "KillSwitch",
    "MaxDrawdownRule",
    "LeverageLimitRule",
    "PositionLimitRule",
    "RiskControls",
    "EngineRiskState",
    "RiskEvaluationResult",
    # Portfolio & Execution
    "PortfolioMetrics",
    "PortfolioManager",
    "ExecutionEngine",
    "DirectExecutionStrategy",
    "TWAPExecutionStrategy",
    # Paper & Live
    "SlippageModel",
    "FixedSlippageModel",
    "PaperBroker",
    "LiveEngineConfig",
    "LiveTradingEngine",
    # Decision Engine Pipeline
    "DecisionAction",
    "ExecutionUrgency",
    "SignalInput",
    "AggregatedSignal",
    "ConfidenceScore",
    "ResolvedConflict",
    "MarketContext",
    "RiskContext",
    "ExecutionDecision",
    "SignalAggregator",
    "ConfidenceScorer",
    "ConflictResolver",
    "MarketContextEvaluator",
    "RiskContextEvaluator",
    "DecisionEngine",
]
