"""
Unit tests for Machine Learning & AI Suite package.
"""

from decimal import Decimal
import pytest
import pandas as pd
import numpy as np

from alphaquant.ml import (
    CatBoostAlphaModel,
    EnsembleAlphaStacker,
    GARCHVolatilityModel,
    LSTMRecurrentAlphaModel,
    LightGBMAlphaModel,
    ModelEvaluationResult,
    ModelTrainer,
    RandomForestAlphaModel,
    ReinforcementLearningAgent,
    RidgeLassoAlphaModel,
    TransformerAlphaModel,
    XGBoostAlphaModel,
)


@pytest.fixture
def sample_ml_data():
    dates = pd.date_range("2023-01-01", periods=100, freq="D")
    rng = np.random.default_rng(seed=42)

    X = pd.DataFrame(
        {
            "f1": rng.normal(0, 1, 100),
            "f2": rng.normal(0, 1, 100),
            "f3": rng.normal(0, 1, 100),
        },
        index=dates,
    )
    y = pd.Series(0.5 * X["f1"] - 0.3 * X["f2"] + rng.normal(0, 0.1, 100), index=dates, name="target")

    X_train, X_test = X.iloc[:80], X.iloc[80:]
    y_train, y_test = y.iloc[:80], y.iloc[80:]

    return X_train, y_train, X_test, y_test


def test_all_10_ai_models_and_trainer(sample_ml_data):
    X_train, y_train, X_test, y_test = sample_ml_data
    trainer = ModelTrainer()

    models = [
        XGBoostAlphaModel(),
        LightGBMAlphaModel(),
        CatBoostAlphaModel(),
        RandomForestAlphaModel(),
        RidgeLassoAlphaModel(),
        LSTMRecurrentAlphaModel(),
        TransformerAlphaModel(),
        GARCHVolatilityModel(),
        ReinforcementLearningAgent(),
        EnsembleAlphaStacker(),
    ]

    assert len(models) == 10

    for model in models:
        res = trainer.evaluate_model(model, X_train, y_train, X_test, y_test)
        assert isinstance(res, ModelEvaluationResult)
        assert res.model_name == model.model_name
        assert isinstance(res.rank_ic, float)
        assert isinstance(res.directional_accuracy, float)
