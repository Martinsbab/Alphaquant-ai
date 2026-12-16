from typing import List
"""
AlphaQuant AI - Integration Workflow 4: Real Broker Infrastructure (Scenarios 31-40)

Validates AbstractBroker contract compliance across OANDA v20, MT5, IBKR, FIX,
and CCXT adapters using the unified BrokerFactory registry.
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
)
from alphaquant.trading.broker.base import AbstractBroker, AccountBalance, ExecutionReport
from alphaquant.trading.broker.factory import BrokerFactory, BrokerType
from alphaquant.trading.broker.adapters.oanda import OandaBrokerAdapter
from alphaquant.trading.broker.adapters.mt5 import MT5BrokerAdapter
from alphaquant.trading.broker.adapters.ibkr import IBKRBrokerAdapter
from alphaquant.trading.broker.adapters.fix import FIXBrokerAdapter
from alphaquant.trading.broker.adapters.ccxt_adapter import CCXTBrokerAdapter


@pytest.fixture
def market_order():
    return Order.create_market_order(
        symbol=Symbol("EURUSD"),
        side=OrderSide.BUY,
        quantity=Decimal("10000"),
        strategy_id=StrategyId("STRAT_INTEGRATION"),
        signal_id=SignalId("SIG_INTEGRATION"),
    )


# Scenario 31: BrokerFactory OANDA Adapter Instantiation
def test_scenario_31_broker_factory_oanda():
    adapter = BrokerFactory.create_broker(
        BrokerType.OANDA,
        {"account_id": "ACC_1001", "access_token": "TOK_1001", "environment": "practice"},
    )
    assert isinstance(adapter, AbstractBroker)
    assert isinstance(adapter, OandaBrokerAdapter)


# Scenario 32: BrokerFactory MT5 Adapter Instantiation
def test_scenario_32_broker_factory_mt5():
    adapter = BrokerFactory.create_broker(
        "mt5",
        {"account": 123456, "password": "pwd", "server": "DemoServer"},
    )
    assert isinstance(adapter, AbstractBroker)
    assert isinstance(adapter, MT5BrokerAdapter)


# Scenario 33: BrokerFactory IBKR Adapter Instantiation
def test_scenario_33_broker_factory_ibkr():
    adapter = BrokerFactory.create_broker("ibkr", {"host": "127.0.0.1", "port": 7497})
    assert isinstance(adapter, AbstractBroker)
    assert isinstance(adapter, IBKRBrokerAdapter)


# Scenario 34: BrokerFactory FIX Adapter Instantiation
def test_scenario_34_broker_factory_fix():
    adapter = BrokerFactory.create_broker(
        "fix",
        {"sender_comp_id": "SENDER_01", "target_comp_id": "TARGET_01", "host": "127.0.0.1", "port": 9800},
    )
    assert isinstance(adapter, AbstractBroker)
    assert isinstance(adapter, FIXBrokerAdapter)


# Scenario 35: BrokerFactory CCXT Crypto Adapter Instantiation
def test_scenario_35_broker_factory_ccxt():
    adapter = BrokerFactory.create_broker("ccxt", {"exchange_id": "binance"})
    assert isinstance(adapter, AbstractBroker)
    assert isinstance(adapter, CCXTBrokerAdapter)


# Scenario 36: OANDA Broker Connection Lifecycle & Account Balance Query
@pytest.mark.asyncio
async def test_scenario_36_oanda_lifecycle(oanda_adapter):
    await oanda_adapter.connect()
    assert await oanda_adapter.is_connected() is True

    balance = await oanda_adapter.get_account_balance()
    assert isinstance(balance, AccountBalance)
    assert balance.total_equity.amount == Decimal("100000.00")
    assert balance.currency == Currency("USD")

    await oanda_adapter.disconnect()
    assert await oanda_adapter.is_connected() is False


# Scenario 37: MT5 Order Ticket Submission & Execution Notification
@pytest.mark.asyncio
async def test_scenario_37_mt5_order_execution(market_order):
    adapter = MT5BrokerAdapter(account=1001, password="pwd", server="Demo")
    await adapter.connect()

    fills: List[ExecutionReport] = []

    async def on_fill(report: ExecutionReport):
        fills.append(report)

    adapter.register_execution_callback(on_fill)

    response = await adapter.submit_order(market_order)
    assert response.success is True
    assert response.broker_order_id.startswith("MT5_")
    assert len(fills) == 1
    assert fills[0].status == OrderStatus.FILLED

    await adapter.disconnect()


# Scenario 38: IBKR Order Cancellation Workflow
@pytest.mark.asyncio
async def test_scenario_38_ibkr_order_cancellation(market_order):
    adapter = IBKRBrokerAdapter()
    await adapter.connect()

    sub_res = await adapter.submit_order(market_order)
    assert sub_res.success is True

    cancel_res = await adapter.cancel_order(market_order.id)
    assert cancel_res.success is True
    assert cancel_res.status == OrderStatus.CANCELLED

    await adapter.disconnect()


# Scenario 39: FIX 4.2 / 4.4 New Order Single Protocol Execution
@pytest.mark.asyncio
async def test_scenario_39_fix_new_order_single(market_order):
    adapter = FIXBrokerAdapter(sender_comp_id="ALPHA", target_comp_id="ECN", host="127.0.0.1", port=9000)
    await adapter.connect()

    response = await adapter.submit_order(market_order)
    assert response.success is True
    assert response.broker_order_id.startswith("FIX_")
    assert response.status == OrderStatus.SUBMITTED

    await adapter.disconnect()


# Scenario 40: CCXT Crypto Exchange Order Execution & Fee Settlement
@pytest.mark.asyncio
async def test_scenario_40_ccxt_crypto_execution(market_order):
    adapter = CCXTBrokerAdapter(exchange_id="kraken")
    await adapter.connect()

    fills: List[ExecutionReport] = []

    async def on_fill(report: ExecutionReport):
        fills.append(report)

    adapter.register_execution_callback(on_fill)

    response = await adapter.submit_order(market_order)
    assert response.success is True
    assert "KRAKEN" in response.broker_order_id
    assert len(fills) == 1
    assert fills[0].commission.amount > Decimal("0") # Crypto commission fee assessed

    await adapter.disconnect()
