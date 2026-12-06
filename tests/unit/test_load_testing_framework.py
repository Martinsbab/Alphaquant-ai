"""
AlphaQuant AI - Unit Tests for Production Load Testing Framework (Task 2)
"""

import pytest
import asyncio
from tests.performance.resource_monitor import ResourceMonitor, LoadTestMetricsSummary
from tests.performance.tick_generator import HighFrequencyTickGenerator
from tests.performance.trade_history_generator import HistoricalTradeGenerator
from tests.performance.reporter import LoadTestReportGenerator
from tests.performance.load_test_runner import LoadTestOrchestrator


def test_resource_monitor_sampling():
    monitor = ResourceMonitor()
    sample = monitor.sample_now(ws_throughput=10000.0)
    assert sample.cpu_pct >= 0.0
    assert sample.ram_pct >= 0.0
    assert sample.ws_throughput_msgs_sec == 10000.0

    summary = monitor.summarize(duration_sec=5.0)
    assert isinstance(summary, LoadTestMetricsSummary)
    assert summary.avg_ws_throughput_msgs_sec == 10000.0


def test_trade_history_generator():
    df = HistoricalTradeGenerator.generate_trades(count=1000)
    assert len(df) == 1000
    assert "trade_id" in df.columns
    assert "pnl" in df.columns


@pytest.mark.asyncio
async def test_high_frequency_tick_generator():
    gen = HighFrequencyTickGenerator(target_ticks_per_sec=1000)
    ticks_sent = await gen.start_streaming(duration_sec=0.5)
    assert ticks_sent > 0


@pytest.mark.asyncio
async def test_load_test_orchestrator_execution(tmp_path):
    orchestrator = LoadTestOrchestrator(
        duration_sec=1.0,
        target_ticks_per_sec=1000,
        num_strategies=5,
        num_ws_clients=10,
        num_api_users=5,
    )
    result = await orchestrator.run()
    assert "summary" in result
    assert result["summary"].total_ticks_generated > 0
