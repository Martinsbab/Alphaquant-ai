"""
AlphaQuant AI - Concurrent Strategy Engine Simulator

Runs 100 parallel strategy execution tasks producing high-frequency order signals.
"""

from __future__ import annotations

import asyncio
from decimal import Decimal
import random
import time
from typing import List

from alphaquant.domain.entities.order import Order
from alphaquant.shared.kernel.types import OrderSide, OrderType, PortfolioId, StrategyId, Symbol
from alphaquant.shared.kernel.utils import generate_id


class ConcurrentStrategySimulator:
    """
    Simulates 100 concurrent algorithmic trading strategies generating signals.
    """

    def __init__(self, num_strategies: int = 100) -> None:
        self.num_strategies = num_strategies

    async def run_strategies(self, duration_sec: float) -> List[Order]:
        """
        Executes num_strategies concurrent loops for duration_sec, producing orders.
        """
        orders: List[Order] = []
        end_time = time.time() + duration_sec
        symbols = [Symbol("EURUSD"), Symbol("GBPUSD"), Symbol("BTCUSD")]

        async def strategy_loop(strat_idx: int):
            strat_id = StrategyId(f"STRAT_CONCURRENT_{strat_idx:03d}")
            while time.time() < end_time:
                sym = random.choice(symbols)
                side = random.choice([OrderSide.BUY, OrderSide.SELL])
                qty = Decimal(str(random.choice([10000, 20000, 50000])))

                order = Order(
                    portfolio_id=PortfolioId(generate_id()),
                    symbol=sym,
                    side=side,
                    order_type=OrderType.MARKET,
                    quantity=qty,
                    strategy_id=strat_id,
                )
                orders.append(order)
                await asyncio.sleep(random.uniform(0.05, 0.20))

        tasks = [asyncio.create_task(strategy_loop(i)) for i in range(self.num_strategies)]
        await asyncio.gather(*tasks)

        return orders
