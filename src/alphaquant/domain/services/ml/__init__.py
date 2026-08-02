"""
AlphaQuant AI - Machine Learning Package

Quantitative machine learning framework split into modular components:
- Feature Selection
- Data Splitter (Time Series Purged Splits)
- Training Pipeline
- Evaluation Metrics
- Prediction Engine
- Model Registry & Metadata
- Model Loader (Serialization)
- Probability Engine (Calibration & Signal Mapping)
"""

from alphaquant.domain.services.ml.data_splitter import TimeSeriesDataSplitter
from alphaquant.domain.services.ml.evaluation import MLEvaluator, ModelEvaluationMetrics
from alphaquant.domain.services.ml.feature_selection import FeatureSelector
from alphaquant.domain.services.ml.model_loader import ModelLoader
from alphaquant.domain.services.ml.model_registry import ModelMetadata, ModelRegistry, ModelStage
from alphaquant.domain.services.ml.prediction import PredictionEngine
from alphaquant.domain.services.ml.probability_engine import ProbabilityEngine
from alphaquant.domain.services.ml.training_pipeline import MLTrainingPipeline

__all__ = [
    "FeatureSelector",
    "TimeSeriesDataSplitter",
    "MLTrainingPipeline",
    "MLEvaluator",
    "ModelEvaluationMetrics",
    "PredictionEngine",
    "ModelRegistry",
    "ModelMetadata",
    "ModelStage",
    "ModelLoader",
    "ProbabilityEngine",
]
