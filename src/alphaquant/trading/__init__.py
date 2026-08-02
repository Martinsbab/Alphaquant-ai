"""
AlphaQuant AI - Trading Engine Package

Top-level exports for the 8 core Trading Engine components:
- Broker Interface
- Signal Generator
- Trade Validator
- Portfolio Manager
- Execution Engine
- Risk Controls
- Paper Trading Engine
- Live Trading Engine
"""

from alphaquant.trading.broker import (
    AbstractBroker,
    AccountBalance,
    BrokerOrderResponse,
    ExecutionReport,
)
from alphaquant.trading.execution import (
    DirectExecutionStrategy,
    ExecutionAlgoStrategy,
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
    # Broker Interface
    "AbstractBroker",
    "AccountBalance",
    "BrokerOrderResponse",
    "ExecutionReport",
    # Signal Generator
    "BaseSignalRule",
    "TechnicalSignalRule",
    "CompositeSignalRule",
    "SignalGenerator",
    # Trade Validator
    "TradeValidator",
    "ValidationResult",
    "OrderInvariantRule",
    "AssetSpecificationRule",
    "AccountCashRule",
    # Portfolio Manager
    "PortfolioManager",
    "PortfolioMetrics",
    # Execution Engine
    "ExecutionEngine",
    "ExecutionAlgoStrategy",
    "DirectExecutionStrategy",
    "TWAPExecutionStrategy",
    # Risk Controls
    "RiskControls",
    "RiskEvaluationResult",
    "EngineRiskState",
    "KillSwitch",
    "MaxDrawdownRule",
    "LeverageLimitRule",
    "PositionLimitRule",
    # Paper Trading Engine
    "PaperBroker",
    "SlippageModel",
    "FixedSlippageModel",
    # Live Trading Engine
    "LiveTradingEngine",
    "LiveEngineConfig",
]
