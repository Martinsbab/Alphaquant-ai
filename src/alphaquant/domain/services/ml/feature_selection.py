"""
AlphaQuant AI - Machine Learning Feature Selection

Service for automated quantitative feature selection:
Variance thresholding, collinearity filtering, and tree-based feature importance ranking.
"""

from __future__ import annotations

from typing import List, Optional, Tuple
import logging
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.feature_selection import VarianceThreshold

logger = logging.getLogger(__name__)


class FeatureSelector:
    """
    Feature Selection pipeline for quantitative financial feature matrices.
    """

    def remove_low_variance(self, X: pd.DataFrame, threshold: float = 0.01) -> pd.DataFrame:
        """
        Filter out feature columns with variance below threshold.

        Args:
            X: Input feature matrix DataFrame.
            threshold: Minimum variance threshold.

        Returns:
            Filtered feature matrix DataFrame.
        """
        numeric_cols = X.select_dtypes(include=[np.number]).columns
        if len(numeric_cols) == 0:
            return X

        selector = VarianceThreshold(threshold=threshold)
        selector.fit(X[numeric_cols])
        selected_cols = numeric_cols[selector.get_support()]

        logger.info(f"Variance thresholding ({threshold}) kept {len(selected_cols)} / {len(numeric_cols)} features")
        return X[selected_cols]

    def remove_collinear_features(self, X: pd.DataFrame, correlation_threshold: float = 0.85) -> pd.DataFrame:
        """
        Identify and remove highly collinear feature columns based on pairwise correlation.

        Args:
            X: Input feature matrix DataFrame.
            correlation_threshold: Correlation coefficient threshold (e.g. 0.85).

        Returns:
            DataFrame with collinear features removed.
        """
        corr_matrix = X.corr().abs()
        upper_tri = corr_matrix.where(np.triu(np.ones(corr_matrix.shape), k=1).astype(bool))

        to_drop = [column for column in upper_tri.columns if any(upper_tri[column] > correlation_threshold)]

        logger.info(f"Collinearity filter ({correlation_threshold}) dropped {len(to_drop)} features: {to_drop}")
        return X.drop(columns=to_drop)

    def select_top_k_features(
        self, X: pd.DataFrame, y: pd.Series, k: int = 20, random_state: int = 42
    ) -> Tuple[pd.DataFrame, pd.Series]:
        """
        Select top K features based on Random Forest feature importances.

        Args:
            X: Input feature matrix DataFrame.
            y: Target label Series.
            k: Number of top features to select.
            random_state: Random state seed.

        Returns:
            Tuple of (Filtered_X_DataFrame, feature_importances_Series).
        """
        clean_mask = ~(X.isnull().any(axis=1) | y.isnull())
        X_clean = X[clean_mask]
        y_clean = y[clean_mask]

        if len(X_clean.columns) <= k:
            rf = RandomForestClassifier(n_estimators=50, random_state=random_state)
            rf.fit(X_clean, y_clean)
            importances = pd.Series(rf.feature_importances_, index=X_clean.columns).sort_values(ascending=False)
            return X_clean, importances

        rf = RandomForestClassifier(n_estimators=100, random_state=random_state, n_jobs=-1)
        rf.fit(X_clean, y_clean)

        importances = pd.Series(rf.feature_importances_, index=X_clean.columns).sort_values(ascending=False)
        top_k_cols = list(importances.head(k).index)

        logger.info(f"Selected top {k} features by Random Forest importance")
        return X[top_k_cols], importances


__all__ = ["FeatureSelector"]
