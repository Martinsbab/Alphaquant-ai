"""
AlphaQuant AI - Institutional Integration Test Fixtures & Harness

Provides deterministic realistic market data, simulated broker instances,
FastAPI test client, and database connection context for integration workflows.
"""

from decimal import Decimal
from typing import Dict, List
import numpy as np
import pandas as pd
import pytest
from fastapi.testclient import TestClient

from alphaquant.domain.entities.asset import Asset, AssetClass
from alphaquant.domain.entities.order import Order
from alphaquant.domain.entities.portfolio import Portfolio
from alphaquant.domain.entities.position import Position
from alphaquant.domain.entities.signal import Signal
from alphaquant.presentation.api.main import app
from alphaquant.shared.kernel.types import (
    Currency,
    Money,
    OrderSide,
    OrderStatus,
    OrderType,
    SignalDirection,
    SignalId,
    StrategyId,
    Symbol,
    Timestamp,
    now_utc,
)
from alphaquant.trading.broker.adapters.oanda import OandaBrokerAdapter
from alphaquant.trading.broker.adapters.ccxt_adapter import CCXTBrokerAdapter
from alphaquant.trading.broker.factory import BrokerFactory, BrokerType


@pytest.fixture
def realistic_forex_data() -> pd.DataFrame:
    """
    Generates 500 periods of realistic 1-minute EUR/USD OHLCV price bars.
    Includes realistic volatility, spread dynamics, and drift.
    """
    np.random.seed(42) # Fully deterministic seed
    n_periods = 500
    timestamps = pd.date_range(start="2026-01-01 00:00:00", periods=n_periods, freq="1min", tz="UTC")

    returns = np.random.normal(loc=0.00002, scale=0.0003, size=n_periods)
    price_series = 1.0850 * np.cumprod(1.0 + returns)

    high = price_series * (1.0 + np.abs(np.random.normal(0, 0.0001, n_periods)))
    low = price_series * (1.0 - np.abs(np.random.normal(0, 0.0001, n_periods)))
    open_p = price_series * (1.0 + np.random.normal(0, 0.00005, n_periods))
    volume = np.random.randint(100, 5000, size=n_periods)

    df = pd.DataFrame(
        {
            "open": open_p,
            "high": high,
            "low": low,
            "close": price_series,
            "volume": volume,
        },
        index=timestamps,
    )
    return df


@pytest.fixture
def api_test_client() -> TestClient:
    """FastAPI TestClient for REST and WebSocket integration testing."""
    return TestClient(app)


@pytest.fixture
def sample_portfolio() -> Portfolio:
    """Initializes a clean domain Portfolio entity with $100,000 USD initial capital."""
    return Portfolio.create(
        portfolio_id="PORT_INTEGRATION_01",
        owner_id="TRADER_PRO",
        base_currency=Currency("USD"),
        initial_capital=Money(amount=Decimal("100000.00"), currency=Currency("USD")),
    )


@pytest.fixture
def oanda_adapter() -> OandaBrokerAdapter:
    """Returns connected OANDA broker adapter instance."""
    return OandaBrokerAdapter(account_id="ACC_TEST_01", access_token="TOKEN_TEST_01", environment="practice")
