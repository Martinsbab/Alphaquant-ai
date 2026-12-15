"""Fail-closed checks for broker adapter scaffolds awaiting certification."""

import pytest

from alphaquant.trading.broker.adapters.ccxt_adapter import CCXTBrokerAdapter
from alphaquant.trading.broker.adapters.fix import FIXBrokerAdapter
from alphaquant.trading.broker.adapters.ibkr import IBKRBrokerAdapter
from alphaquant.trading.broker.adapters.mt5 import MT5BrokerAdapter
from alphaquant.trading.broker.adapters.oanda import OandaBrokerAdapter
from alphaquant.trading.broker.factory import BrokerFactory, BrokerType


@pytest.mark.parametrize("broker_type", list(BrokerType))
def test_broker_factory_refuses_uncertified_execution(broker_type):
    with pytest.raises(NotImplementedError, match="not certified"):
        BrokerFactory.create_broker(broker_type, {})


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("adapter_class", "config"),
    [
        (OandaBrokerAdapter, {"account_id": "ACC1", "access_token": "TOKEN1"}),
        (MT5BrokerAdapter, {"account": 123456, "password": "pass", "server": "DemoServer"}),
        (IBKRBrokerAdapter, {}),
        (FIXBrokerAdapter, {"sender_comp_id": "S", "target_comp_id": "T", "host": "127.0.0.1", "port": 9000}),
        (CCXTBrokerAdapter, {"exchange_id": "kraken"}),
    ],
)
async def test_direct_adapter_cannot_connect_or_report_synthetic_balance(adapter_class, config):
    # Some scaffolds do not implement the abstract contract and cannot instantiate.
    try:
        adapter = adapter_class(**config)
    except TypeError as exc:
        assert "abstract" in str(exc)
        return

    with pytest.raises(NotImplementedError, match="Uncertified"):
        await adapter.connect()
    with pytest.raises(NotImplementedError, match="Uncertified"):
        await adapter.get_account_balance()
