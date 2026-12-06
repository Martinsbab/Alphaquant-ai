"""
Unit tests for Phase D Long-Running Paper Trading & Phase E Broker Certification:
- LongRunningPaperTradingOrchestrator (State Checkpointing, Duplicate Fill Deduplication, Portfolio Consistency, Auto-Reconnection)
- BrokerCertificationGuard (0.01 Lots Micro-Lot Safety Cap)
- BrokerCertifier (5-Step Venue Certification Suite)
- Broker Adapters (OANDA, Interactive Brokers, MT5, FIX)
"""

from decimal import Decimal
import os
from pathlib import Path
import pytest

from alphaquant.trading.broker.certification import (
    BrokerCertificationGuard,
    BrokerCertifier,
    FIXBrokerAdapter,
    InteractiveBrokersAdapter,
    MT5BrokerAdapter,
    MicroLotCertificationViolationError,
    OandaBrokerAdapter,
)
from alphaquant.trading.paper.long_running_orchestrator import LongRunningPaperTradingOrchestrator


def test_long_running_paper_trading_orchestrator(tmp_path: Path):
    chk_file = tmp_path / "test_paper_chk.json"
    orchestrator = LongRunningPaperTradingOrchestrator(
        checkpoint_path=str(chk_file),
        initial_cash=100000.0,
    )

    # 1. Process Fill Report
    ok = orchestrator.process_fill_report("fill-1", "ord-1", "EUR/USD", "BUY", Decimal("1000"), Decimal("1.1000"))
    assert ok is True
    assert len(orchestrator.positions) == 1
    assert orchestrator.cash_balance == Decimal("98900.00")

    # 2. Duplicate Fill Report (Idempotency Shield)
    dup = orchestrator.process_fill_report("fill-1", "ord-1", "EUR/USD", "BUY", Decimal("1000"), Decimal("1.1000"))
    assert dup is False
    assert orchestrator.cash_balance == Decimal("98900.00")

    # 3. Portfolio Consistency Assertion
    is_consistent, msg = orchestrator.verify_portfolio_consistency()
    assert is_consistent is True

    # 4. State Persistence Checkpoint Verification
    assert chk_file.exists()

    # 5. Restore Checkpoint in New Instance
    new_orch = LongRunningPaperTradingOrchestrator(checkpoint_path=str(chk_file))
    assert new_orch.cash_balance == Decimal("98900.00")
    assert "EUR/USD" in new_orch.positions


@pytest.mark.asyncio
async def test_auto_reconnection_loop():
    orchestrator = LongRunningPaperTradingOrchestrator()
    orchestrator.is_running = True

    reconnect_attempts = 0

    async def mock_reconnect():
        nonlocal reconnect_attempts
        reconnect_attempts += 1
        return reconnect_attempts >= 2

    success = await orchestrator.handle_broker_disconnection(mock_reconnect)
    assert success is True
    assert orchestrator.is_connected is True
    assert orchestrator.reconnect_attempts == 0


def test_micro_lot_certification_guard():
    # 1. 0.01 Lots Approved
    assert BrokerCertificationGuard.validate_order_size(Decimal("0.01"), "EUR/USD") is True

    # 2. > 0.01 Lots Rejected with MicroLotCertificationViolationError
    with pytest.raises(MicroLotCertificationViolationError):
        BrokerCertificationGuard.validate_order_size(Decimal("0.10"), "EUR/USD")


@pytest.mark.asyncio
async def test_broker_certification_suite_oanda():
    adapter = OandaBrokerAdapter()
    certifier = BrokerCertifier("OANDA v20")

    report = await certifier.run_certification_suite(
        connect_fn=adapter.connect,
        place_order_fn=adapter.submit_micro_lot_order,
        cancel_order_fn=adapter.cancel_order,
        reconnect_fn=adapter.reconnect,
    )

    assert report.overall_passed is True
    assert report.max_allowed_lots == 0.01
    assert len(report.step_results) == 5


@pytest.mark.asyncio
async def test_broker_certification_suite_ib():
    adapter = InteractiveBrokersAdapter()
    certifier = BrokerCertifier("Interactive Brokers")

    report = await certifier.run_certification_suite(
        connect_fn=adapter.connect,
        place_order_fn=adapter.submit_micro_lot_order,
        cancel_order_fn=adapter.cancel_order,
        reconnect_fn=adapter.reconnect,
    )

    assert report.overall_passed is True


@pytest.mark.asyncio
async def test_broker_certification_suite_mt5_and_fix():
    mt5 = MT5BrokerAdapter()
    fix = FIXBrokerAdapter()

    cert_mt5 = BrokerCertifier("MetaTrader 5")
    cert_fix = BrokerCertifier("FIX 4.4 Engine")

    rep_mt5 = await cert_mt5.run_certification_suite(mt5.connect, mt5.submit_micro_lot_order, mt5.cancel_order, mt5.reconnect)
    rep_fix = await cert_fix.run_certification_suite(fix.connect, fix.submit_micro_lot_order, fix.cancel_order, fix.reconnect)

    assert rep_mt5.overall_passed is True
    assert rep_fix.overall_passed is True
