"""Paper execution must preserve cash, order identity and limit semantics."""

from decimal import Decimal
from uuid import uuid4

import pytest

from alphaquant.domain.entities.order import Order
from alphaquant.domain.entities.portfolio import Portfolio
from alphaquant.shared.kernel.types import Currency, OrderSide, OrderStatus, OrderType, PortfolioId, Symbol
from alphaquant.trading.execution.engine import ExecutionEngine
from alphaquant.trading.paper.engine import FixedSlippageModel, PaperBroker


def order(portfolio_id, side, kind=OrderType.MARKET, price=None, quantity="10"):
    return Order(
        portfolio_id=portfolio_id, symbol=Symbol("AAPL"), side=side,
        order_type=kind, quantity=Decimal(quantity), price=price,
    )


@pytest.fixture
def portfolio_id():
    return PortfolioId(uuid4())


@pytest.mark.asyncio
async def test_unbacked_sell_cannot_create_paper_cash(portfolio_id):
    broker = PaperBroker(initial_cash=Decimal("1000"))
    await broker.connect()
    await broker.on_market_tick(Symbol("AAPL"), Decimal("10"))
    result = await broker.submit_order(order(portfolio_id, OrderSide.SELL))
    assert result.success is False
    assert result.status == OrderStatus.REJECTED
    assert (await broker.get_account_balance()).cash_balance.amount == Decimal("1000")
    assert await broker.get_positions() == {}


@pytest.mark.asyncio
async def test_limit_requires_real_tick_and_crossing(portfolio_id):
    broker = PaperBroker(
        initial_cash=Decimal("1000"), commission_rate=Decimal("0"),
        slippage_model=FixedSlippageModel(0),
    )
    await broker.connect()
    buy = order(portfolio_id, OrderSide.BUY, OrderType.LIMIT, Decimal("10"))
    accepted = await broker.submit_order(buy)
    assert accepted.status == OrderStatus.SUBMITTED
    assert await broker.get_positions() == {}
    await broker.on_market_tick(Symbol("AAPL"), Decimal("11"))
    assert buy.status == OrderStatus.SUBMITTED
    await broker.on_market_tick(Symbol("AAPL"), Decimal("9"))
    assert buy.status == OrderStatus.FILLED
    assert (await broker.get_account_balance()).cash_balance.amount == Decimal("910")
    assert (await broker.submit_order(buy)).success is False
    assert (await broker.get_account_balance()).cash_balance.amount == Decimal("910")

    sell = order(portfolio_id, OrderSide.SELL, OrderType.MARKET)
    await broker.on_market_tick(Symbol("AAPL"), Decimal("12"))
    assert (await broker.submit_order(sell)).status == OrderStatus.FILLED
    assert (await broker.get_account_balance()).cash_balance.amount == Decimal("1030")
    assert await broker.get_positions() == {}


@pytest.mark.asyncio
async def test_invalid_paper_tick_is_rejected():
    broker = PaperBroker()
    await broker.connect()
    with pytest.raises(ValueError, match="positive"):
        await broker.on_market_tick(Symbol("AAPL"), Decimal("0"))
    assert await broker.get_positions() == {}


@pytest.mark.asyncio
async def test_execution_engine_receives_one_paper_fill(portfolio_id, caplog):
    broker = PaperBroker(
        commission_rate=Decimal("0"), slippage_model=FixedSlippageModel(0)
    )
    engine = ExecutionEngine(broker)
    portfolio = Portfolio(name="Paper test", base_currency=Currency("USD"))
    await broker.connect()
    await broker.on_market_tick(Symbol("AAPL"), Decimal("10"))
    buy = order(portfolio.id, OrderSide.BUY)
    result = await engine.submit_order(buy, portfolio)
    assert result.is_valid, result.errors
    assert buy.filled_quantity == Decimal("10")
    assert len(buy.trades) == 1
    assert "Execution callback error" not in caplog.text


@pytest.mark.asyncio
async def test_execution_engine_rejection_and_cancellation_are_terminal_once(portfolio_id):
    broker = PaperBroker(
        initial_cash=Decimal("50"), commission_rate=Decimal("0"),
        slippage_model=FixedSlippageModel(0),
    )
    engine = ExecutionEngine(broker)
    portfolio = Portfolio(name="Paper test", base_currency=Currency("USD"))
    await broker.connect()
    await broker.on_market_tick(Symbol("AAPL"), Decimal("10"))
    too_large = order(portfolio.id, OrderSide.BUY, quantity="10")
    result = await engine.submit_order(too_large, portfolio)
    assert result.is_valid is False
    assert "Broker rejected order" in result.errors[0]
    assert too_large.status == OrderStatus.REJECTED
    assert (await broker.get_account_balance()).cash_balance.amount == Decimal("50")

    queued = order(portfolio.id, OrderSide.BUY, OrderType.LIMIT, Decimal("4"))
    accepted = await engine.submit_order(queued, portfolio)
    assert accepted.is_valid
    assert queued.status == OrderStatus.SUBMITTED
    cancelled = await engine.cancel_order(queued.id)
    assert cancelled.success
    assert queued.status == OrderStatus.CANCELLED
    assert queued.id not in engine._active_orders


@pytest.mark.asyncio
async def test_modify_order_rejects_invalid_quantity_and_price(portfolio_id):
    broker = PaperBroker()
    await broker.connect()
    queued = order(portfolio_id, OrderSide.BUY, OrderType.LIMIT, Decimal("4"))
    await broker.submit_order(queued)
    assert not (await broker.modify_order(queued.id, new_quantity=Decimal("-1"))).success
    assert not (await broker.modify_order(queued.id, new_price=Decimal("0"))).success
    assert queued.quantity == Decimal("10")
    assert queued.price == Decimal("4")
