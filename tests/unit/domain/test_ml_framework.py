"""
Unit tests for modular Machine Learning framework:
Feature Selection, Data Splitter, Training Pipeline, Evaluation, Prediction, Model Registry, Model Loader, and Probability Engine.
"""

from pathlib import Path
import numpy as np
import pandas as pd
import pytest

from alphaquant.domain.services.ml import (
    FeatureSelector,
    MLEvaluator,
    MLTrainingPipeline,
    ModelLoader,
    ModelRegistry,
    ModelStage,
    PredictionEngine,
    ProbabilityEngine,
    TimeSeriesDataSplitter,
)


@pytest.fixture
def sample_ml_dataset() -> tuple[pd.DataFrame, pd.Series]:
    np.random.seed(42)
    n = 200
    dates = pd.date_range("2026-01-01", periods=n, freq="1D")

    f1 = np.random.normal(0, 1, n)
    f2 = f1 * 0.99 + np.random.normal(0, 0.01, n)  # Collinear with f1
    f3 = np.random.uniform(0, 10, n)
    f4 = np.full(n, 5.0)  # Zero variance

    X = pd.DataFrame({"f1": f1, "f2": f2, "f3": f3, "f4": f4}, index=dates)
    y = pd.Series((f1 > 0).astype(int), index=dates)

    return X, y


class TestMLFramework:
    def test_feature_selector(self, sample_ml_dataset: tuple[pd.DataFrame, pd.Series]) -> None:
        X, y = sample_ml_dataset
        selector = FeatureSelector()

        # 1. Variance threshold
        X_var = selector.remove_low_variance(X, threshold=0.01)
        assert "f4" not in X_var.columns

        # 2. Collinearity
        X_nocorr = selector.remove_collinear_features(X[["f1", "f2", "f3"]], correlation_threshold=0.85)
        assert "f2" not in X_nocorr.columns

        # 3. Top K selection
        X_top, importances = selector.select_top_k_features(X_var, y, k=2)
        assert len(X_top.columns) <= 2
        assert len(importances) > 0

    def test_time_series_data_splitter(self, sample_ml_dataset: tuple[pd.DataFrame, pd.Series]) -> None:
        X, _ = sample_ml_dataset
        splitter = TimeSeriesDataSplitter()

        train_df, val_df, test_df = splitter.split_temporal(X, train_pct=0.70, val_pct=0.15, test_pct=0.15, purge_bars=5)

        assert len(train_df) > 0
        assert len(val_df) > 0
        assert len(test_df) > 0
        assert train_df.index[-1] < val_df.index[0]
        assert val_df.index[-1] < test_df.index[0]

    def test_training_pipeline_and_prediction_engine(
        self, sample_ml_dataset: tuple[pd.DataFrame, pd.Series]
    ) -> None:
        X, y = sample_ml_dataset
        X_clean = X[["f1", "f3"]]

        pipeline = MLTrainingPipeline(model_type="random_forest")
        model = pipeline.fit(X_clean, y)

        predictor = PredictionEngine()
        pred_df = predictor.predict(model, X_clean)

        assert "prediction" in pred_df.columns
        assert "probability" in pred_df.columns
        assert "confidence_score" in pred_df.columns
        assert len(pred_df) == len(X_clean)

    def test_evaluator(self, sample_ml_dataset: tuple[pd.DataFrame, pd.Series]) -> None:
        X, y = sample_ml_dataset
        X_clean = X[["f1", "f3"]]

        pipeline = MLTrainingPipeline(model_type="random_forest")
        model = pipeline.fit(X_clean, y)

        predictor = PredictionEngine()
        pred_df = predictor.predict(model, X_clean)

        evaluator = MLEvaluator()
        metrics = evaluator.evaluate(y, pred_df["prediction"], y_prob=pred_df["probability"])

        assert metrics.accuracy >= 0.0 and metrics.accuracy <= 1.0
        assert metrics.f1_score >= 0.0 and metrics.f1_score <= 1.0
        assert metrics.roc_auc is not None and metrics.roc_auc >= 0.0

    def test_model_registry_and_loader(
        self, tmp_path: Path, sample_ml_dataset: tuple[pd.DataFrame, pd.Series]
    ) -> None:
        X, y = sample_ml_dataset
        X_clean = X[["f1", "f3"]]

        pipeline = MLTrainingPipeline(model_type="logistic_regression")
        model = pipeline.fit(X_clean, y)

        loader = ModelLoader()
        save_path = tmp_path / "test_model.joblib"
        resolved_path = loader.save_model(model, save_path)
        assert resolved_path.exists()

        loaded_model = loader.load_model(resolved_path)
        assert loaded_model is not None

        registry = ModelRegistry()
        meta = registry.register_model(
            name="nvda_trend_classifier",
            version="1.0.0",
            model_type="logistic_regression",
            artifact_path=str(resolved_path),
            features=list(X_clean.columns),
            metrics={"accuracy": 0.85},
            stage=ModelStage.STAGING,
        )

        assert meta.stage == ModelStage.STAGING
        registry.transition_stage(meta.id, ModelStage.PRODUCTION)
        prod_meta = registry.get_production_model("nvda_trend_classifier")
        assert prod_meta is not None
        assert prod_meta.id == meta.id

    def test_probability_engine(self, sample_ml_dataset: tuple[pd.DataFrame, pd.Series]) -> None:
        engine = ProbabilityEngine(buy_threshold=0.60, sell_threshold=0.40)
        probs = pd.Series([0.75, 0.20, 0.50, 0.85, 0.10])

        signal_df = engine.generate_signal_from_probability(probs)
        assert list(signal_df["signal"]) == ["BUY", "SELL", "HOLD", "BUY", "SELL"]
        assert "signal_strength" in signal_df.columns
