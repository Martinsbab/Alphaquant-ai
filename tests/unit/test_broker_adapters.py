"""
AlphaQuant AI - Unit Tests for Milestone 2 Real Broker Infrastructure
"""

from decimal import Decimal
import pytest

from alphaquant.domain.entities.order import Order
from alphaquant.shared.kernel.types import (
    Currency,
    Money,
    OrderSide,
    OrderStatus,
    OrderType,
    SignalId,
    StrategyId,
    Symbol,
    Timestamp,
    now_utc,
)
from alphaquant.trading.broker.base import AbstractBroker, AccountBalance
from alphaquant.trading.broker.factory import BrokerFactory, BrokerType
from alphaquant.trading.broker.adapters.oanda import OandaBrokerAdapter
from alphaquant.trading.broker.adapters.mt5 import MT5BrokerAdapter
from alphaquant.trading.broker.adapters.ibkr import IBKRBrokerAdapter
from alphaquant.trading.broker.adapters.fix import FIXBrokerAdapter
from alphaquant.trading.broker.adapters.ccxt_adapter import CCXTBrokerAdapter


@pytest.fixture
def sample_order():
    return Order.create_market_order(
        symbol=Symbol("EURUSD"),
        side=OrderSide.BUY,
        quantity=Decimal("10000"),
        strategy_id=StrategyId("STRAT_1"),
        signal_id=SignalId("SIG_1"),
    )


@pytest.mark.asyncio
async def test_broker_factory_creation():
    oanda = BrokerFactory.create_broker(
        BrokerType.OANDA, {"account_id": "123", "access_token": "token"}
    )
    assert isinstance(oanda, AbstractBroker)
    assert isinstance(oanda, OandaBrokerAdapter)

    mt5 = BrokerFactory.create_broker(
        "mt5", {"account": 100, "password": "pwd", "server": "demo"}
    )
    assert isinstance(mt5, MT5BrokerAdapter)

    ibkr = BrokerFactory.create_broker("ibkr", {})
    assert isinstance(ibkr, IBKRBrokerAdapter)

    fix_b = BrokerFactory.create_broker(
        "fix", {"sender_comp_id": "S1", "target_comp_id": "T1", "host": "127.0.0.1", "port": 9800}
    )
    assert isinstance(fix_b, FIXBrokerAdapter)

    ccxt_b = BrokerFactory.create_broker("ccxt", {"exchange_id": "binance"})
    assert isinstance(ccxt_b, CCXTBrokerAdapter)


@pytest.mark.asyncio
async def test_oanda_adapter_lifecycle(sample_order):
    adapter = OandaBrokerAdapter(account_id="ACC1", access_token="TOKEN1")
    await adapter.connect()
    assert await adapter.is_connected() is True

    balance = await adapter.get_account_balance()
    assert isinstance(balance, AccountBalance)
    assert balance.total_equity.amount == Decimal("100000.00")

    # Execution callback capture
    executions = []

    async def callback(report):
        executions.append(report)

    adapter.register_execution_callback(callback)

    response = await adapter.submit_order(sample_order)
    assert response.success is True
    assert response.status == OrderStatus.SUBMITTED
    assert len(executions) == 1
    assert executions[0].symbol == Symbol("EURUSD")

    await adapter.disconnect()
    assert await adapter.is_connected() is False


@pytest.mark.asyncio
async def test_mt5_adapter_lifecycle(sample_order):
    adapter = MT5BrokerAdapter(account=123456, password="pass", server="DemoServer")
    await adapter.connect()
    res = await adapter.submit_order(sample_order)
    assert res.success is True
    assert res.broker_order_id.startswith("MT5_")
    await adapter.disconnect()


@pytest.mark.asyncio
async def test_ibkr_adapter_lifecycle(sample_order):
    adapter = IBKRBrokerAdapter()
    await adapter.connect()
    res = await adapter.submit_order(sample_order)
    assert res.success is True
    assert res.broker_order_id.startswith("IBKR_")
    await adapter.disconnect()


@pytest.mark.asyncio
async def test_fix_adapter_lifecycle(sample_order):
    adapter = FIXBrokerAdapter(sender_comp_id="S", target_comp_id="T", host="127.0.0.1", port=9000)
    await adapter.connect()
    res = await adapter.submit_order(sample_order)
    assert res.success is True
    assert res.broker_order_id.startswith("FIX_")
    await adapter.disconnect()


@pytest.mark.asyncio
async def test_ccxt_adapter_lifecycle(sample_order):
    adapter = CCXTBrokerAdapter(exchange_id="kraken")
    await adapter.connect()
    res = await adapter.submit_order(sample_order)
    assert res.success is True
    assert "KRAKEN" in res.broker_order_id
    await adapter.disconnect()
