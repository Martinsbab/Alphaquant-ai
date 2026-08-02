"""
AlphaQuant AI - Quantitative Machine Learning & AI Package

Exports for abstract base interfaces, 10+ AI models, and model trainer/evaluator.
"""

from alphaquant.ml.base import (
    AbstractAlphaModel,
)
from alphaquant.ml.models import (
    CatBoostAlphaModel,
    EnsembleAlphaStacker,
    GARCHVolatilityModel,
    LSTMRecurrentAlphaModel,
    LightGBMAlphaModel,
    RandomForestAlphaModel,
    ReinforcementLearningAgent,
    RidgeLassoAlphaModel,
    TransformerAlphaModel,
    XGBoostAlphaModel,
)
from alphaquant.ml.trainer import (
    ModelEvaluationResult,
    ModelTrainer,
)

__all__ = [
    # Base Contract
    "AbstractAlphaModel",
    # 10+ AI Models
    "XGBoostAlphaModel",
    "LightGBMAlphaModel",
    "CatBoostAlphaModel",
    "RandomForestAlphaModel",
    "RidgeLassoAlphaModel",
    "LSTMRecurrentAlphaModel",
    "TransformerAlphaModel",
    "GARCHVolatilityModel",
    "ReinforcementLearningAgent",
    "EnsembleAlphaStacker",
    # Trainer
    "ModelEvaluationResult",
    "ModelTrainer",
]
