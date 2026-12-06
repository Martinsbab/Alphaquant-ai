"""
AlphaQuant AI - Strategy Research Laboratory Package

Top-level exports for research sessions, experiments, experiment manager, dataset manager,
reproducible metadata, strategy lab orchestration, walk-forward validation,
Monte Carlo stochastic simulations, market regime detection, feature importance analysis,
hyperparameter optimization, strategy comparison analysis, robustness evaluation,
and institutional report generation.
"""

from alphaquant.domain.services.research.dataset_manager import (
    DataSplit,
    DatasetManager,
    DatasetVersion,
)
from alphaquant.domain.services.research.experiment import (
    Experiment,
    ExperimentResult,
    ExperimentState,
)
from alphaquant.domain.services.research.experiment_manager import (
    ExperimentFilter,
    ExperimentManager,
)
from alphaquant.domain.services.research.feature_importance import (
    FeatureImportanceAnalyzer,
    FeatureImportanceReport,
    ImportanceMethod,
)
from alphaquant.domain.services.research.metadata import (
    AbstractMetadataRepository,
    ExperimentComparison,
    ExperimentMetadata,
    SQLiteMetadataRepository,
)
from alphaquant.domain.services.research.monte_carlo import (
    MonteCarloConfig,
    MonteCarloResult,
    MonteCarloSimulator,
    SimulationMethod,
)
from alphaquant.domain.services.research.parameter_optimizer import (
    OptimizationConfig,
    OptimizationMethod,
    OptimizationResult,
    ParameterSpec,
    ParameterType,
    StrategyParameterOptimizer,
)
from alphaquant.domain.services.research.regime_detection import (
    GaussianHMM,
    MarketRegimeDetector,
    MarketRegimeType,
    RegimeDetectionResult,
    RegimeProbability,
)
from alphaquant.domain.services.research.report_generator import (
    ReportFormat,
    ResearchReportData,
    ResearchReportGenerator,
)
from alphaquant.domain.services.research.research_session import (
    ResearchSession,
)
from alphaquant.domain.services.research.robustness_analyzer import (
    PillarScore,
    RobustnessPillar,
    RobustnessReport,
    StrategyRobustnessAnalyzer,
)
from alphaquant.domain.services.research.strategy_comparator import (
    ComparisonReport,
    StrategyComparator,
    StrategyPerformanceProfile,
)
from alphaquant.domain.services.research.strategy_lab import (
    StrategyLab,
)
from alphaquant.domain.services.research.walk_forward import (
    FoldType,
    WalkForwardFold,
    WalkForwardMetric,
    WalkForwardValidator,
)

__all__ = [
    # Metadata
    "ExperimentMetadata",
    "ExperimentComparison",
    "AbstractMetadataRepository",
    "SQLiteMetadataRepository",
    # Datasets
    "DatasetVersion",
    "DataSplit",
    "DatasetManager",
    # Experiments & Management
    "ExperimentState",
    "ExperimentResult",
    "Experiment",
    "ExperimentFilter",
    "ExperimentManager",
    # Sessions
    "ResearchSession",
    # Strategy Lab Core
    "StrategyLab",
    # Walk Forward Validation
    "FoldType",
    "WalkForwardFold",
    "WalkForwardMetric",
    "WalkForwardValidator",
    # Monte Carlo Simulations
    "SimulationMethod",
    "MonteCarloConfig",
    "MonteCarloResult",
    "MonteCarloSimulator",
    # Regime Detection
    "MarketRegimeType",
    "RegimeProbability",
    "RegimeDetectionResult",
    "GaussianHMM",
    "MarketRegimeDetector",
    # Feature Importance
    "ImportanceMethod",
    "FeatureImportanceReport",
    "FeatureImportanceAnalyzer",
    # Hyperparameter Optimization
    "OptimizationMethod",
    "ParameterType",
    "ParameterSpec",
    "OptimizationConfig",
    "OptimizationResult",
    "StrategyParameterOptimizer",
    # Strategy Comparator
    "StrategyPerformanceProfile",
    "ComparisonReport",
    "StrategyComparator",
    # Robustness Analyzer
    "RobustnessPillar",
    "PillarScore",
    "RobustnessReport",
    "StrategyRobustnessAnalyzer",
    # Report Generator
    "ReportFormat",
    "ResearchReportData",
    "ResearchReportGenerator",
]
