"""
Unit tests for Feature Importance & Selection module.
"""

from decimal import Decimal
import pytest
import pandas as pd
import numpy as np

from alphaquant.domain.services.research.feature_importance import (
    FeatureImportanceAnalyzer,
    FeatureImportanceReport,
)


@pytest.fixture
def sample_feature_data():
    rng = np.random.default_rng(seed=42)
    n_samples = 100

    # Feature 1 strongly correlates with y, Feature 2 moderate, Feature 3 noise
    f1 = rng.normal(0, 1, size=n_samples)
    f2 = rng.normal(0, 1, size=n_samples)
    f3 = rng.normal(0, 1, size=n_samples)
    y = 3.0 * f1 + 1.5 * f2 + rng.normal(0, 0.5, size=n_samples)

    X = pd.DataFrame(
        {
            "feature_strong": f1,
            "feature_moderate": f2,
            "feature_noise": f3,
        }
    )
    return X, pd.Series(y, name="target")


def test_feature_importance_analyzer(sample_feature_data):
    X, y = sample_feature_data
    analyzer = FeatureImportanceAnalyzer()

    report = analyzer.analyze_features(X, y, top_k=2)

    assert isinstance(report, FeatureImportanceReport)
    assert len(report.top_features) == 2
    assert "feature_strong" in report.top_features
    assert "feature_strong" in report.rankings_df["feature"].values

    assert report.correlation_matrix.shape == (4, 4)  # 3 features + target
    assert len(report.feature_stability) == 3

    json_output = report.to_json()
    assert "top_features" in json_output
