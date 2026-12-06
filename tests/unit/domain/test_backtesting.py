"""
Unit tests for modular Backtesting framework:
Sprint 11 Portfolio Simulation Tracker & Sprint 12 Institutional Performance Analytics
"""

from datetime import datetime, timezone
from decimal import Decimal
import numpy as np
import pandas as pd
import pytest

from alphaquant.domain.entities.trade import Trade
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

    def test_sprint_11_portfolio_simulation_8_metrics(self) -> None:
        portfolio = BacktestPortfolio(initial_capital=Decimal("100000.00"), default_leverage=10.0)

        # 1. Open Position: Buy 100 AAPL @ $150
        portfolio.update_position("AAPL", Decimal("100"), Decimal("150.00"), side="BUY")

        # 2. Mark-to-Market Price increase to $160
        portfolio.update_market_prices({"AAPL": Decimal("160.00")})

        snap1 = portfolio.get_portfolio_snapshot()
        assert snap1.equity == 101000.00
        assert snap1.unrealized_pnl == 1000.00
        assert snap1.gross_exposure == 16000.00
        assert snap1.used_margin == 1600.00
        assert snap1.sector_exposure.get("Technology") == 100.0

        # 3. Close 50 shares @ $170
        portfolio.update_position("AAPL", Decimal("50"), Decimal("170.00"), side="SELL")

        snap2 = portfolio.get_portfolio_snapshot()
        assert snap2.realized_pnl == 1000.00

        # 4. Drawdown calculation
        portfolio.update_market_prices({"AAPL": Decimal("120.00")})
        dd_amt, dd_pct = portfolio.get_drawdown()
        assert dd_amt > Decimal("0")
        assert dd_pct > 0.0

    def test_sprint_12_performance_analytics_16_metrics(self) -> None:
        """
        Test Sprint 12 Performance Analytics:
        1. CAGR, 2. Sharpe, 3. Sortino, 4. Calmar, 5. Profit Factor, 6. Expectancy,
        7. Max Drawdown, 8. Recovery Factor, 9. Avg Win, 10. Avg Loss, 11. Avg Holding Time,
        12. Consecutive Wins/Losses, 13. Monthly Returns, 14. Annual Returns, 15. Trade Distribution, 16. Equity Curve
        """
        evaluator = PerformanceEvaluator()
        reporter = BacktestReporter()

        dates = pd.date_range("2026-01-01", periods=100, freq="1D")
        np.random.seed(42)
        returns = np.random.normal(0.001, 0.01, size=100)
        equity_vals = 100000.0 * np.cumprod(1.0 + returns)
        equity_series = pd.Series(equity_vals, index=dates)

        t1 = Trade(order_id="o1", portfolio_id="p1", symbol="AAPL", side=OrderSide.BUY, quantity=Decimal("10"), price=Decimal("100"), realized_pnl=Decimal("200"))
        t2 = Trade(order_id="o2", portfolio_id="p1", symbol="AAPL", side=OrderSide.BUY, quantity=Decimal("10"), price=Decimal("100"), realized_pnl=Decimal("300"))
        t3 = Trade(order_id="o3", portfolio_id="p1", symbol="AAPL", side=OrderSide.BUY, quantity=Decimal("10"), price=Decimal("100"), realized_pnl=Decimal("-150"))

        metrics = evaluator.evaluate(equity_series, trades=[t1, t2, t3])

        assert isinstance(metrics, BacktestMetrics)
        assert metrics.cagr is not None
        assert metrics.sharpe_ratio is not None
        assert metrics.sortino_ratio is not None
        assert metrics.calmar_ratio is not None
        assert metrics.max_drawdown is not None
        assert metrics.recovery_factor is not None
        assert float(metrics.profit_factor) == pytest.approx(500.0 / 150.0, abs=0.01)
        assert metrics.expectancy is not None
        assert metrics.max_consecutive_wins == 2
        assert metrics.max_consecutive_losses == 1
        assert len(metrics.monthly_returns) > 0
        assert metrics.drawdown_series is not None

        markdown_report = reporter.generate_markdown_report("InstitutionalRun_1", metrics)
        assert "Institutional Backtest Report" in markdown_report
        assert "Recovery Factor" in markdown_report
        assert "Streak" in markdown_report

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
        assert len(om.get_submitted_orders()) == 1

        om.cancel_order(order.id)
        assert len(om.get_active_orders()) == 0

    def test_position_sizer(self) -> None:
        equity = Decimal("100000.00")
        price = Decimal("200.00")

        sizer_pct = PositionSizer(model=SizingModel.FIXED_PERCENT, pct_allocation=Decimal("0.10"))
        qty_pct = sizer_pct.calculate_quantity(price, equity)
        assert qty_pct == Decimal("50")

        sizer_atr = PositionSizer(model=SizingModel.VOLATILITY_ATR, risk_pct=Decimal("0.01"), atr_multiplier=Decimal("2.0"))
        qty_atr = sizer_atr.calculate_quantity(price, equity, atr=Decimal("5.00"))
        assert qty_atr == Decimal("100")

    def test_risk_manager(self) -> None:
        rm = BacktestRiskManager(max_position_pct=Decimal("0.25"), max_leverage=Decimal("1.0"))
        portfolio = BacktestPortfolio(initial_capital=Decimal("100000.00"))
        om = BacktestOrderManager()

        valid_order = om.create_order("AAPL", OrderSide.BUY, OrderType.MARKET, Decimal("100"), price=Decimal("200.00"))
        is_ok, reason = rm.validate_order(valid_order, portfolio)
        assert is_ok is True

        excessive_order = om.create_order("AAPL", OrderSide.BUY, OrderType.MARKET, Decimal("200"), price=Decimal("200.00"))
        is_ok, reason = rm.validate_order(excessive_order, portfolio)
        assert is_ok is False

    def test_execution_simulator(self) -> None:
        sim = ExecutionSimulator(slippage_pct=Decimal("0.001"), commission_rate=Decimal("0.001"))
        om = BacktestOrderManager()
        order = om.create_order("TSLA", OrderSide.BUY, OrderType.MARKET, Decimal("10"))

        bar = {"open": Decimal("200.00"), "high": Decimal("205.00"), "low": Decimal("198.00"), "close": Decimal("202.00")}
        fill_res = sim.execute_order(order, bar)

        assert fill_res is not None
        fill_price, fill_qty, commission = fill_res

        assert fill_price == Decimal("200.2000")
        assert fill_qty == Decimal("10")
        assert order.status == OrderStatus.FILLED
