"""
AlphaQuant AI - Presentation Layer REST API Routes

FastAPI REST endpoints delegating requests to Application Use Cases.
"""

from __future__ import annotations

from typing import Any, Dict

from alphaquant.application.use_cases.execute_trade_use_case import (
    ExecuteTradeCommand,
    ExecuteTradeUseCase,
)
from alphaquant.application.use_cases.run_experiment_use_case import (
    RunExperimentCommand,
    RunExperimentUseCase,
)

try:
    from fastapi import APIRouter, HTTPException, status
    from pydantic import BaseModel, Field
    FASTAPI_AVAILABLE = True
except ImportError:
    FASTAPI_AVAILABLE = False
    APIRouter = object
    BaseModel = object

if FASTAPI_AVAILABLE:
    router = APIRouter(prefix="/api/v1", tags=["Trading & Research"])
else:
    router = None


def execute_trade_endpoint(request_dict: Dict[str, Any]) -> Dict[str, Any]:
    """
    Presentation Layer REST endpoint for trade signal processing.
    Delegates to ExecuteTradeUseCase in Application Layer.
    """
    use_case = ExecuteTradeUseCase()
    command = ExecuteTradeCommand(
        symbol=request_dict.get("symbol", "BTC/USD"),
        direction=request_dict.get("direction", 1),
        weight=request_dict.get("weight", 1.0),
        strategy_name=request_dict.get("strategy_name", "MomentumAlpha"),
        raw_score=request_dict.get("raw_score", 0.5),
        available_cash=request_dict.get("available_cash", 100000.0),
        max_position_size=request_dict.get("max_position_size", 10000.0),
    )

    res = use_case.execute(command)

    return {
        "success": res.success,
        "decision_id": res.decision_id,
        "symbol": res.symbol,
        "action": res.action,
        "target_size": res.target_size,
        "confidence": res.confidence,
        "urgency": res.urgency,
        "reasoning": res.reasoning,
    }


def run_experiment_endpoint(request_dict: Dict[str, Any]) -> Dict[str, Any]:
    """
    Presentation Layer REST endpoint for strategy research experiment.
    Delegates to RunExperimentUseCase in Application Layer.
    """
    use_case = RunExperimentUseCase()
    command = RunExperimentCommand(
        experiment_name=request_dict.get("experiment_name", "Exp_01"),
        strategy_name=request_dict.get("strategy_name", "EMA_Crossover"),
        dataset_name=request_dict.get("dataset_name", "SP500_Daily"),
        parameters=request_dict.get("parameters", {"fast_period": 10, "slow_period": 30}),
    )

    res = use_case.execute(command)

    return {
        "success": res.success,
        "experiment_id": res.experiment_id,
        "sharpe_ratio": res.sharpe_ratio,
        "cagr": res.cagr,
        "max_drawdown": res.max_drawdown,
        "reproducibility_checksum": res.reproducibility_checksum,
    }


__all__ = ["router", "execute_trade_endpoint", "run_experiment_endpoint"]
