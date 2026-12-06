"""
AlphaQuant AI - High-Frequency Tick Generator

Generates high-frequency level-1 and level-2 market tick bursts up to 10,000 ticks/sec
for throughput and WebSocket stream load testing.
"""

from __future__ import annotations

import asyncio
from datetime import datetime, timezone
import random
import time
from typing import Callable, List, Optional


class HighFrequencyTickGenerator:
    """
    High-Frequency Market Data Tick Generator.
    """

    def __init__(self, target_ticks_per_sec: int = 10000) -> None:
        self.target_ticks_per_sec = target_ticks_per_sec
        self._running: bool = False

    async def start_streaming(
        self,
        duration_sec: float,
        on_tick_callback: Optional[Callable[[dict], None]] = None,
    ) -> int:
        """
        Streams market ticks at target_ticks_per_sec rate for duration_sec.
        """
        self._running = True
        total_ticks_sent = 0
        base_price = 1.0850
        symbols = ["EURUSD", "GBPUSD", "USDJPY", "BTCUSD"]

        start_time = time.time()
        end_time = start_time + duration_sec

        batch_size = max(1, self.target_ticks_per_sec // 100) # 100 batches per second (10ms interval)

        while time.time() < end_time and self._running:
            batch_start = time.time()
            for _ in range(batch_size):
                sym = random.choice(symbols)
                spread = 0.00012
                base_price += random.choice([-0.00005, 0.00005])

                tick = {
                    "symbol": sym,
                    "bid": round(base_price, 5),
                    "ask": round(base_price + spread, 5),
                    "spread": spread,
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                }
                total_ticks_sent += 1

                if on_tick_callback:
                    on_tick_callback(tick)

            elapsed_batch = time.time() - batch_start
            sleep_time = max(0.0, 0.01 - elapsed_batch)
            if sleep_time > 0:
                await asyncio.sleep(sleep_time)

        return total_ticks_sent
