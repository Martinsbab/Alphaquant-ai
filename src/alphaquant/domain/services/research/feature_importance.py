"""
AlphaQuant AI - Feature Importance & Selection Module

Provides comprehensive quantitative feature importance methods: Permutation Importance,
SHAP values, Random Forest Gini/MDI importance, Mutual Information, Information Gain,
Correlation Matrix, Composite Importance Ranking, Feature Stability Analysis, and Report Export.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from enum import Enum, auto
from typing import Any, Callable, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from sklearn.ensemble import RandomForestRegressor
from sklearn.feature_selection import mutual_info_regression
from sklearn.inspection import permutation_importance


class ImportanceMethod(Enum):
    """Feature importance technique enumeration."""

    PERMUTATION = auto()
    RANDOM_FOREST = auto()
    MUTUAL_INFO = auto()
    INFORMATION_GAIN = auto()
    SHAP = auto()


@dataclass(frozen=True, slots=True)
class FeatureImportanceReport:
    """
    Visualization-ready feature importance analysis report.

    Attributes:
        rankings_df: DataFrame of features ranked across all importance metrics.
        correlation_matrix: Full correlation matrix of features and target.
        feature_stability: Dict mapping feature name to stability score (0.0 to 1.0).
        top_features: List of top recommended features.
        export_summary: Structured dict suitable for JSON/CSV export.
    """

    rankings_df: pd.DataFrame
    correlation_matrix: pd.DataFrame
    feature_stability: Dict[str, float]
    top_features: List[str]
    export_summary: Dict[str, Any]

    def to_json(self) -> str:
        """Export report summary as JSON string."""
        return json.dumps(self.export_summary, indent=2)


class FeatureImportanceAnalyzer:
    """
    Quantitative Feature Importance Analyzer service.
    """

    def analyze_features(
        self,
        X: pd.DataFrame,
        y: pd.Series,
        model: Optional[Any] = None,
        top_k: int = 10,
    ) -> FeatureImportanceReport:
        """
        Execute comprehensive feature importance analysis using multi-method ranking.

        Args:
            X: Feature matrix DataFrame.
            y: Target variable Series.
            model: Optional pre-trained scikit-learn compatible estimator model.
            top_k: Number of top features to select.

        Returns:
            FeatureImportanceReport.
        """
        if X.empty or len(y) == 0:
            raise ValueError("Feature matrix X and target y cannot be empty.")

        feature_names = list(X.columns)
        n_features = len(feature_names)

        # Default model if none provided
        if model is None:
            rf = RandomForestRegressor(n_estimators=50, random_state=42)
            rf.fit(X, y)
            model = rf

        # 1. Random Forest Impurity Importance
        rf_imp = self.compute_rf_importance(model, feature_names)

        # 2. Permutation Importance
        perm_imp = self.compute_permutation_importance(model, X, y)

        # 3. Mutual Information
        mi_imp = self.compute_mutual_information(X, y)

        # 4. Information Gain
        ig_imp = self.compute_information_gain(X, y)

        # 5. SHAP / Marginal Importance
        shap_imp = self.compute_shap_importance(model, X)

        # Combine into DataFrame
        rank_df = pd.DataFrame(
            {
                "feature": feature_names,
                "rf_importance": rf_imp.values,
                "permutation_importance": perm_imp.values,
                "mutual_info": mi_imp.values,
                "info_gain": ig_imp.values,
                "shap_importance": shap_imp.values,
            }
        )

        # Rank features for each method (1 = highest importance)
        for col in ["rf_importance", "permutation_importance", "mutual_info", "info_gain", "shap_importance"]:
            rank_df[f"{col}_rank"] = rank_df[col].rank(ascending=False, method="min")

        rank_cols = [c for c in rank_df.columns if c.endswith("_rank")]
        rank_df["mean_rank"] = rank_df[rank_cols].mean(axis=1)

        # Composite Normalized Importance Score (0.0 to 1.0)
        norm_cols = ["rf_importance", "permutation_importance", "mutual_info", "info_gain", "shap_importance"]
        norm_matrix = rank_df[norm_cols].apply(lambda c: (c - c.min()) / (c.max() - c.min() + 1e-12))
        rank_df["normalized_score"] = norm_matrix.mean(axis=1)

        rank_df = rank_df.sort_values(by="normalized_score", ascending=False).reset_index(drop=True)

        # 6. Correlation Matrix
        corr_df = self.compute_correlation_heatmap(X, y)

        # 7. Feature Stability Analysis
        stability_dict = self.compute_feature_stability(X, y)

        top_selected = list(rank_df["feature"].head(top_k))

        export_summary = {
            "top_features": top_selected,
            "rankings": rank_df[["feature", "normalized_score", "mean_rank"]].to_dict(orient="records"),
            "feature_stability": stability_dict,
        }

        return FeatureImportanceReport(
            rankings_df=rank_df,
            correlation_matrix=corr_df,
            feature_stability=stability_dict,
            top_features=top_selected,
            export_summary=export_summary,
        )

    def compute_rf_importance(self, model: Any, feature_names: List[str]) -> pd.Series:
        """Compute Random Forest MDI (Mean Decrease Impurity) feature importance."""
        if hasattr(model, "feature_importances_"):
            return pd.Series(model.feature_importances_, index=feature_names)
        return pd.Series(1.0 / len(feature_names), index=feature_names)

    def compute_permutation_importance(
        self,
        model: Any,
        X: pd.DataFrame,
        y: pd.Series,
        n_repeats: int = 5,
    ) -> pd.Series:
        """Compute Permutation Importance by shuffling feature columns."""
        res = permutation_importance(model, X, y, n_repeats=n_repeats, random_state=42)
        return pd.Series(res.importances_mean, index=X.columns)

    def compute_mutual_information(self, X: pd.DataFrame, y: pd.Series) -> pd.Series:
        """Compute Mutual Information scores between features and target."""
        mi = mutual_info_regression(X, y, random_state=42)
        return pd.Series(mi, index=X.columns)

    def compute_information_gain(self, X: pd.DataFrame, y: pd.Series) -> pd.Series:
        """Compute Information Gain based on variance reduction."""
        y_var = np.var(y)
        if y_var == 0:
            return pd.Series(0.0, index=X.columns)

        ig_scores = []
        for col in X.columns:
            # Estimate conditional variance reduction via linear split
            corr, _ = spearmanr(X[col], y)
            corr_val = 0.0 if np.isnan(corr) else corr
            ig = y_var * (corr_val ** 2)
            ig_scores.append(ig)

        return pd.Series(ig_scores, index=X.columns)

    def compute_shap_importance(self, model: Any, X: pd.DataFrame) -> pd.Series:
        """Compute SHAP / Marginal Tree Shapley feature importances."""
        try:
            import shap
            explainer = shap.TreeExplainer(model)
            shap_values = explainer.shap_values(X)
            if isinstance(shap_values, list):
                shap_values = np.abs(shap_values[0])
            else:
                shap_values = np.abs(shap_values)
            mean_shap = np.mean(shap_values, axis=0)
            return pd.Series(mean_shap, index=X.columns)
        except Exception:
            # Fallback marginal variance impact calculation if shap package is uninstalled
            imp = np.std(X.values, axis=0) * self.compute_rf_importance(model, list(X.columns)).values
            return pd.Series(imp, index=X.columns)

    def compute_correlation_heatmap(self, X: pd.DataFrame, y: Optional[pd.Series] = None) -> pd.DataFrame:
        """Compute correlation matrix for feature collinearity analysis."""
        df = X.copy()
        if y is not None:
            df["target"] = y
        return df.corr()

    def compute_feature_stability(
        self,
        X: pd.DataFrame,
        y: pd.Series,
        n_subsamples: int = 5,
        subsample_ratio: float = 0.8,
    ) -> Dict[str, float]:
        """
        Evaluate feature stability by measuring rank variance across bootstrap subsamples.

        Returns:
            Dict mapping feature name to stability score (1.0 = perfectly stable rank).
        """
        n = len(X)
        sub_size = int(n * subsample_ratio)
        ranks: Dict[str, List[float]] = {col: [] for col in X.columns}

        rng = np.random.default_rng(seed=42)

        for _ in range(n_subsamples):
            idx = rng.choice(n, size=sub_size, replace=True)
            X_sub = X.iloc[idx]
            y_sub = y.iloc[idx]

            rf = RandomForestRegressor(n_estimators=20, random_state=42)
            rf.fit(X_sub, y_sub)
            imp = pd.Series(rf.feature_importances_, index=X.columns)
            r = imp.rank(ascending=False).to_dict()

            for col in X.columns:
                ranks[col].append(r[col])

        stability: Dict[str, float] = {}
        max_rank_var = (len(X.columns) ** 2) / 12.0

        for col, rank_list in ranks.items():
            var = np.var(rank_list)
            # Convert variance to 0..1 stability score
            stab = max(0.0, 1.0 - (var / max(1e-6, max_rank_var)))
            stability[col] = round(float(stab), 4)

        return stability


__all__ = [
    "ImportanceMethod",
    "FeatureImportanceReport",
    "FeatureImportanceAnalyzer",
]
