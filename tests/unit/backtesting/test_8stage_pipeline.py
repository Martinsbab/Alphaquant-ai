"""
Unit tests for the 8-Stage Institutional Backtesting Architecture Pipeline:
Market Data → Strategy → Risk Engine → Order Generation → Execution Simulator → Broker Simulator → Portfolio → Performance Analytics
"""

from decimal import Decimal
from datetime import datetime, timedelta, timezone
import pandas as pd
import pytest

from alphaquant.backtesting import (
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
from alphaquant.domain.entities.signal import Signal
from alphaquant.shared.kernel.types import SignalDirection


def create_sample_market_data() -> dict[str, pd.DataFrame]:
    """Generate deterministic sample market data for testing."""
    start_date = datetime(2025, 1, 1, tzinfo=timezone.utc)
    dates = [start_date + timedelta(days=i) for i in range(10)]
    
    # Prices trending upward
    prices = [100.0, 102.0, 101.0, 104.0, 106.0, 108.0, 107.0, 110.0, 112.0, 115.0]
    
    df = pd.DataFrame({
        "open": prices,
        "high": [p * 1.01 for p in prices],
        "low": [p * 0.99 for p in prices],
        "close": prices,
        "volume": [10000] * 10,
    }, index=pd.DatetimeIndex(dates))
    
    return {"AAPL": df}


def simple_momentum_signal_fn(symbol: str, current_bar, history: pd.DataFrame) -> SignalDirection | None:
    """Simple strategy rule: buy if current price > 5-day SMA."""
    if len(history) >= 3:
        sma = history["close"].tail(3).mean()
        if float(current_bar.close) > sma:
            return SignalDirection.LONG
    return SignalDirection.FLAT


class TestInstitutional8StagePipeline:
    def test_individual_stages(self) -> None:
        data = create_sample_market_data()
        
        # Stage 1: Market Data Engine
        mkt_engine = Stage1MarketDataEngine(data)
        assert len(mkt_engine.timestamps) == 10
        first_ts = mkt_engine.timestamps[0]
        bar = mkt_engine.get_bar("AAPL", first_ts)
        assert bar is not None
        assert bar.close == Decimal("100.0")

        # Stage 2: Strategy Engine
        strategy = Stage2StrategyEngine(strategy_id="strat_001", signal_fn=simple_momentum_signal_fn)
        sig = strategy.generate_signal("AAPL", bar, data["AAPL"].loc[:first_ts])
        # On day 1 history len = 1, so no signal
        assert sig is None

        # Stage 3: Risk Engine
        risk_engine = Stage3RiskEngine(max_position_pct=Decimal("0.20"))
        # Create a mock long signal
        test_sig = Signal(symbol="AAPL", direction=SignalDirection.LONG, price=Decimal("100.0"))
        portfolio_tracker = Stage7PortfolioTracker(initial_capital=Decimal("100000.00"))
        is_ok = risk_engine.validate_signal(test_sig, portfolio_tracker.portfolio, Decimal("100.0"))
        assert is_ok is True

        # Stage 4: Order Generation
        order_gen = Stage4OrderGeneration()
        order = order_gen.generate_order(test_sig, portfolio_tracker.portfolio, Decimal("100.0"))
        assert order is not None
        assert order.symbol == "AAPL"

        # Stage 5: Execution Simulator
        exec_sim = Stage5ExecutionSimulator(slippage_pct=Decimal("0.001"), commission_rate=Decimal("0.001"))
        fill_res = exec_sim.simulate_execution(order, bar)
        assert fill_res is not None
        fill_p, fill_q, comm = fill_res
        assert fill_p == Decimal("100.1")  # 100 * 1.001

        # Stage 6: Broker Simulator
        broker_sim = Stage6BrokerSimulator()
        trade = broker_sim.process_fill(order, fill_p, fill_q, comm, first_ts)
        assert trade.quantity == fill_q
        assert len(broker_sim.trades) == 1

        # Stage 7: Portfolio Tracker
        portfolio_tracker.process_trade(trade)
        portfolio_tracker.mark_to_market(first_ts, {"AAPL": Decimal("100.1")})
        assert "AAPL" in portfolio_tracker.portfolio.positions
        assert portfolio_tracker.portfolio.positions["AAPL"].quantity == fill_q

        # Stage 8: Performance Analytics
        analytics = Stage8PerformanceAnalytics()
        eq_series = portfolio_tracker.portfolio.get_equity_series()
        metrics = analytics.evaluate(eq_series, broker_sim.trades, Decimal("100000.00"))
        assert metrics.total_trades == 1

    def test_full_pipeline_orchestrator(self) -> None:
        data = create_sample_market_data()
        strategy = Stage2StrategyEngine(strategy_id="strat_momentum", signal_fn=simple_momentum_signal_fn)

        pipeline = InstitutionalBacktestPipeline(
            initial_capital=Decimal("100000.00"),
            slippage_pct=Decimal("0.0005"),
            commission_rate=Decimal("0.0005"),
        )

        metrics, report = pipeline.run(data=data, strategy=strategy)

        assert metrics.initial_capital == Decimal("100000.00")
        assert metrics.total_trades > 0
        assert "AlphaQuant AI - Backtest Performance Report" in report
        assert "Total Trades" in report
