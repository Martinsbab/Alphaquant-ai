"""
Unit tests for modular Backtesting framework:
Portfolio, Order Manager, Trade Manager, Position Sizer, Risk Manager, Execution Simulator, Performance Metrics, and Reports.
"""

from datetime import datetime, timezone
from decimal import Decimal
import numpy as np
import pandas as pd
import pytest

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
from alphaquant.shared.kernel.types import OrderSide, OrderStatus, OrderType


class TestBacktestingFramework:
    def test_portfolio_tracker(self) -> None:
        portfolio = BacktestPortfolio(initial_capital=Decimal("100000.00"))
        assert portfolio.calculate_total_equity() == Decimal("100000.00")

        # Buy 100 shares of AAPL @ $150
        pos = portfolio.update_position("AAPL", Decimal("100"), Decimal("150.00"), side="BUY")
        assert pos.quantity == Decimal("100")
        assert portfolio.cash_balance == Decimal("85000.00")

        # Mark-to-market price increase to $160
        portfolio.update_market_prices({"AAPL": Decimal("160.00")})
        assert portfolio.calculate_total_equity() == Decimal("101000.00")

        # Record equity
        now = datetime.now(timezone.utc)
        portfolio.record_equity(now)
        series = portfolio.get_equity_series()
        assert len(series) == 1
        assert series.iloc[0] == 101000.00

    def test_order_manager(self) -> None:
        om = BacktestOrderManager()
        order = om.create_order(
            symbol="NVDA",
            side=OrderSide.BUY,
            order_type=OrderType.LIMIT,
            quantity=Decimal("50"),
            price=Decimal("120.00"),
        )
        assert order.symbol == "NVDA"
        assert len(om.get_active_orders()) == 1

        om.submit_order(order.id)
        om.cancel_order(order.id, reason="Testing cancel")
        assert len(om.get_active_orders()) == 0

    def test_trade_manager_and_fifo_pnl(self) -> None:
        tm = BacktestTradeManager()

        # Buy 10 shares @ 100
        t1 = tm.record_fill("ord1", "MSFT", OrderSide.BUY, Decimal("10"), Decimal("100.00"))
        assert t1.realized_pnl is None

        # Sell 10 shares @ 120 (Commission $2)
        t2 = tm.record_fill("ord2", "MSFT", OrderSide.SELL, Decimal("10"), Decimal("120.00"), commission=Decimal("2.00"))
        # Realized PnL = (10 * 120) - (10 * 100) - 2 = 200 - 2 = 198
        assert t2.realized_pnl == Decimal("198.00")
        assert tm.get_total_realized_pnl() == Decimal("198.00")

    def test_position_sizer(self) -> None:
        equity = Decimal("100000.00")
        price = Decimal("200.00")

        # 1. Fixed Percent (10% of 100k = 10k -> 50 shares)
        sizer_pct = PositionSizer(model=SizingModel.FIXED_PERCENT, pct_allocation=Decimal("0.10"))
        qty_pct = sizer_pct.calculate_quantity(price, equity)
        assert qty_pct == Decimal("50")

        # 2. Volatility ATR (1% risk of 100k = $1000, ATR=5, multiplier=2 -> stop distance = 10 -> qty = 100)
        sizer_atr = PositionSizer(model=SizingModel.VOLATILITY_ATR, risk_pct=Decimal("0.01"), atr_multiplier=Decimal("2.0"))
        qty_atr = sizer_atr.calculate_quantity(price, equity, atr=Decimal("5.00"))
        assert qty_atr == Decimal("100")

    def test_risk_manager(self) -> None:
        rm = BacktestRiskManager(max_position_pct=Decimal("0.25"), max_leverage=Decimal("1.0"))
        portfolio = BacktestPortfolio(initial_capital=Decimal("100000.00"))

        om = BacktestOrderManager()

        # Approved Order ($20,000 <= $25,000 max position)
        valid_order = om.create_order("AAPL", OrderSide.BUY, OrderType.MARKET, Decimal("100"), price=Decimal("200.00"))
        is_ok, reason = rm.validate_order(valid_order, portfolio)
        assert is_ok is True

        # Rejected Order ($40,000 > $25,000 max position)
        excessive_order = om.create_order("AAPL", OrderSide.BUY, OrderType.MARKET, Decimal("200"), price=Decimal("200.00"))
        is_ok, reason = rm.validate_order(excessive_order, portfolio)
        assert is_ok is False
        assert "exceeds max position limit" in reason

    def test_execution_simulator(self) -> None:
        sim = ExecutionSimulator(slippage_pct=Decimal("0.001"), commission_rate=Decimal("0.001"))
        om = BacktestOrderManager()
        order = om.create_order("TSLA", OrderSide.BUY, OrderType.MARKET, Decimal("10"))

        bar = {"open": Decimal("200.00"), "high": Decimal("205.00"), "low": Decimal("198.00"), "close": Decimal("202.00")}
        fill_res = sim.execute_order(order, bar)

        assert fill_res is not None
        fill_price, fill_qty, commission = fill_res

        # Fill price = 200 * 1.001 = 200.20
        assert fill_price == Decimal("200.2000")
        assert fill_qty == Decimal("10")
        assert order.status == OrderStatus.FILLED

    def test_performance_evaluator_and_reporter(self) -> None:
        evaluator = PerformanceEvaluator()
        reporter = BacktestReporter()

        dates = pd.date_range("2026-08-01", periods=10, freq="1D")
        equity = pd.Series([100000, 101000, 102000, 101500, 103000, 104000, 103500, 105000, 106000, 107000], index=dates)

        tm = BacktestTradeManager()
        tm.record_fill("o1", "AAPL", OrderSide.BUY, Decimal("10"), Decimal("150"))
        t_closed = tm.record_fill("o2", "AAPL", OrderSide.SELL, Decimal("10"), Decimal("160"), commission=Decimal("2"))

        metrics = evaluator.evaluate(equity, [t_closed], initial_capital=Decimal("100000.00"))
        assert metrics.total_trades == 1
        assert metrics.winning_trades == 1
        assert metrics.total_return > Decimal("0")

        md_report = reporter.generate_markdown_report("Run_Test", metrics)
        assert "# Backtest Report: Run_Test" in md_report

        orm_result = reporter.build_orm_result("strat_123", "Run_Test", dates[0], dates[-1], metrics)
        assert orm_result.strategy_id == "strat_123"
        assert orm_result.total_trades == 1
