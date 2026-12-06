"""
AlphaQuant AI - Historical Trade Batch Generator

Generates and persists 50,000 realistic historical trade records to stress-test
performance metrics calculations and database query speeds.
"""

from __future__ import annotations

from decimal import Decimal
import numpy as np
import pandas as pd

from alphaquant.domain.entities.trade import Trade
from alphaquant.shared.kernel.types import Currency, Money, OrderId, OrderSide, Symbol, Timestamp, now_utc
from alphaquant.shared.kernel.utils import generate_id


class HistoricalTradeGenerator:
    """
    Generates 50,000 trade objects for historical database insertion and performance analytics stress testing.
    """

    @staticmethod
    def generate_trades(count: int = 50000) -> pd.DataFrame:
        """
        Generates 50,000 realistic trade entries as a Pandas DataFrame.
        """
        np.random.seed(42)

        symbols = np.random.choice(["EURUSD", "GBPUSD", "USDJPY", "BTCUSD"], size=count)
        sides = np.random.choice(["BUY", "SELL"], size=count)
        quantities = np.random.choice([10000, 20000, 50000, 100000], size=count)
        base_prices = np.random.uniform(1.0500, 1.1200, size=count)
        pnl = np.random.normal(loc=15.0, scale=80.0, size=count)
        durations = np.random.randint(60, 14400, size=count)

        df = pd.DataFrame(
            {
                "trade_id": [f"TRD_{i:06d}" for i in range(count)],
                "symbol": symbols,
                "side": sides,
                "quantity": quantities,
                "price": base_prices,
                "pnl": pnl,
                "holding_duration_sec": durations,
            }
        )
        return df
