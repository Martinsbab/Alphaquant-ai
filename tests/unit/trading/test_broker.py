"""
Unit tests for Broker Interface and DTOs.
"""

from decimal import Decimal
import pytest

from alphaquant.shared.kernel.types import Currency, Money, Symbol
from alphaquant.trading.broker.base import (
    AccountBalance,
    BrokerOrderResponse,
    OrderBookLevel,
    OrderBookSnapshot,
)


def test_account_balance_free_margin():
    usd = Currency("USD")
    eq = Money(amount=Decimal("100000.00"), currency=usd)
    cash = Money(amount=Decimal("80000.00"), currency=usd)
    buying_power = Money(amount=Decimal("160000.00"), currency=usd)
    used_margin = Money(amount=Decimal("20000.00"), currency=usd)

    balance = AccountBalance(
        total_equity=eq,
        cash_balance=cash,
        buying_power=buying_power,
        used_margin=used_margin,
    )

    assert balance.free_margin.amount == Decimal("80000.00")


def test_order_book_snapshot_spread():
    bids = [OrderBookLevel(price=Decimal("150.00"), quantity=Decimal("100"))]
    asks = [OrderBookLevel(price=Decimal("150.10"), quantity=Decimal("200"))]
    snapshot = OrderBookSnapshot(
        symbol=Symbol("AAPL"),
        bids=bids,
        asks=asks,
    )

    assert snapshot.top_bid.price == Decimal("150.00")
    assert snapshot.top_ask.price == Decimal("150.10")
    assert snapshot.spread == Decimal("0.10")
