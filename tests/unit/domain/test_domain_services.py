"""
Unit tests for AlphaQuant AI domain services (TradingDomainService, RiskDomainService, PortfolioDomainService).
"""

from decimal import Decimal
import pandas as pd
import pytest

from alphaquant.domain.entities.asset import Asset
from alphaquant.domain.entities.portfolio import Portfolio
from alphaquant.domain.exceptions.domain_exceptions import RiskLimitViolationError
from alphaquant.domain.services.portfolio_domain_service import PortfolioDomainService
from alphaquant.domain.services.risk_domain_service import RiskDomainService
from alphaquant.domain.services.trading_domain_service import TradingDomainService
from alphaquant.shared.kernel.types import (
    AssetClass,
    Exchange,
    OrderSide,
    OrderStatus,
    OrderType,
    Symbol,
)


class TestDomainServices:
    """Unit tests for domain services."""

    def test_trading_service_create_and_execute(self) -> None:
        trading_service = TradingDomainService()
        portfolio = Portfolio(name="Main Portfolio", cash_balance=Decimal("50000.00"))
        asset = Asset(
            symbol=Symbol("MSFT"),
            name="Microsoft Corp",
            asset_class=AssetClass.EQUITY,
            exchange=Exchange("NASDAQ"),
            tick_size=Decimal("0.01"),
            lot_size=Decimal("1"),
        )

        order = trading_service.create_order(
            portfolio=portfolio,
            asset=asset,
            side=OrderSide.BUY,
            order_type=OrderType.LIMIT,
            quantity=Decimal("100"),
            price=Decimal("300.00"),
        )
        assert order.symbol == "MSFT"
        assert order.quantity == Decimal("100")
        assert order.price == Decimal("300.00")

        trade = trading_service.process_execution(
            order=order,
            portfolio=portfolio,
            fill_quantity=Decimal("100"),
            fill_price=Decimal("300.00"),
            commission=Decimal("5.00"),
        )
        assert order.status == OrderStatus.FILLED
        assert trade.price == Decimal("300.00")
        assert portfolio.cash_balance == Decimal("19995.00")

    def test_risk_service_checks(self) -> None:
        risk_service = RiskDomainService(max_position_size_pct=0.20)
        portfolio = Portfolio(name="Risk Test Portfolio", cash_balance=Decimal("10000.00"))
        asset = Asset(
            symbol=Symbol("GOOGL"),
            name="Alphabet Inc",
            asset_class=AssetClass.EQUITY,
            exchange=Exchange("NASDAQ"),
        )
        trading_service = TradingDomainService()

        # Order that breaches 20% max position limit (3000 / 10000 = 30%)
        order = trading_service.create_order(
            portfolio=portfolio,
            asset=asset,
            side=OrderSide.BUY,
            order_type=OrderType.LIMIT,
            quantity=Decimal("30"),
            price=Decimal("100.00"),
        )

        with pytest.raises(RiskLimitViolationError):
            risk_service.validate_pre_trade_order(portfolio, order)

    def test_portfolio_service_rebalance_and_analytics(self) -> None:
        portfolio_service = PortfolioDomainService()
        portfolio = Portfolio(name="Analytics Portfolio", cash_balance=Decimal("10000.00"))
        portfolio.apply_execution(
            symbol=Symbol("AAPL"),
            side=OrderSide.BUY,
            quantity=Decimal("20"),
            price=Decimal("100.00"),
        )
        # Total equity = 8000 cash + 2000 position = 10000

        target_weights = {Symbol("AAPL"): 0.40, Symbol("MSFT"): 0.30}
        prices = {Symbol("AAPL"): Decimal("100.00"), Symbol("MSFT"): Decimal("200.00")}

        instructions = portfolio_service.compute_rebalance_orders(portfolio, target_weights, prices)
        assert len(instructions) == 2

        # Equity curve analytics test
        dates = pd.date_range(start="2023-01-01", periods=10, freq="D")
        equity = pd.Series([10000, 10100, 10250, 10150, 10300, 10400, 10350, 10500, 10600, 10700], index=dates)

        stats = portfolio_service.calculate_performance_summary(equity)
        assert stats["total_return"] == pytest.approx(0.07, abs=1e-3)
        assert stats["annualized_return"] > 0
        assert "sharpe_ratio" in stats
