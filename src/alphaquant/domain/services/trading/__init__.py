"""
AlphaQuant AI - Trading Engine Package

Complete quantitative trading engine split into modular components:
- Broker Interface & Paper Broker
- Signal Generator
- Trade Validator
- Live Portfolio Manager
- Execution Engine
- Real-Time Risk Controls & Circuit Breakers
- Paper Trading Engine
- Live Trading Engine
"""

from alphaquant.domain.services.trading.broker_interface import AbstractBrokerInterface, SimulatedPaperBroker
from alphaquant.domain.services.trading.execution_engine import LiveExecutionEngine
from alphaquant.domain.services.trading.live_trading import LiveTradingEngine
from alphaquant.domain.services.trading.paper_trading import PaperTradingEngine
from alphaquant.domain.services.trading.portfolio_manager import LivePortfolioManager
from alphaquant.domain.services.trading.risk_controls import RealTimeRiskControls
from alphaquant.domain.services.trading.signal_generator import SignalGenerator
from alphaquant.domain.services.trading.trade_validator import TradeValidator

__all__ = [
    "AbstractBrokerInterface",
    "SimulatedPaperBroker",
    "SignalGenerator",
    "TradeValidator",
    "LivePortfolioManager",
    "LiveExecutionEngine",
    "RealTimeRiskControls",
    "PaperTradingEngine",
    "LiveTradingEngine",
]
