"""
Unit & Integration tests for 4-Layer Clean Architecture API flow:
Presentation Layer -> Application Layer -> Domain Layer -> Infrastructure Layer.
"""

from decimal import Decimal
import pytest

from alphaquant.presentation.api.routes.trading_routes import (
    execute_trade_endpoint,
    run_experiment_endpoint,
)


def test_execute_trade_full_4_layer_flow():
    """
    Test 4-layer Clean Architecture trade execution flow:
    REST Request (Presentation) -> ExecuteTradeUseCase (Application) -> DecisionEngine (Domain) -> Result.
    """
    payload = {
        "symbol": "BTC/USD",
        "direction": 1,
        "weight": 2.0,
        "raw_score": 0.85,
        "strategy_name": "TrendFollower_V1",
        "available_cash": 100000.0,
        "max_position_size": 15000.0,
    }

    data = execute_trade_endpoint(payload)

    assert data["success"] is True
    assert data["symbol"] == "BTC/USD"
    assert data["action"] == "BUY"
    assert data["target_size"] > 0
    assert data["confidence"] > 0.5


def test_run_experiment_full_4_layer_flow():
    """
    Test 4-layer Clean Architecture research experiment flow:
    REST Request (Presentation) -> RunExperimentUseCase (Application) -> StrategyLab (Domain) -> Checksum (Infrastructure).
    """
    payload = {
        "experiment_name": "FastAPI_Experiment_01",
        "strategy_name": "MomentumAlpha",
        "dataset_name": "SP500_Daily",
        "parameters": {"fast_period": 10, "slow_period": 30},
    }

    data = run_experiment_endpoint(payload)

    assert data["success"] is True
    assert data["experiment_id"] is not None
    assert data["sharpe_ratio"] > 0
    assert len(data["reproducibility_checksum"]) == 64  # SHA256 length
