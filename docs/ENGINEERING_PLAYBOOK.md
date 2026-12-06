# 📘 Project AlphaQuant AI — Master Engineering Playbook

---

## 1. Executive Summary & Vision

**Project AlphaQuant AI** is an institutional-grade, high-performance quantitative trading and AI research platform engineered in Python 3.12. The system is architected to support enterprise algorithmic trading, multi-asset portfolio management, automated strategy research, stochastic stress testing, and real-time execution.

### Architectural Scale Specifications
- **Architecture**: Clean Architecture & Domain-Driven Design (DDD)
- **Target Scale**: 250+ Python modules, 80,000–120,000 lines of code
- **Testing Standard**: 1,000+ Unit Tests, 150+ Integration Tests
- **Core Subsystems**: 30+ Research Modules, 15+ Execution Modules, 10+ AI Models

---

## 2. Clean Architecture 4-Layer Hierarchy

Project AlphaQuant AI strictly enforces a 4-layer unidirectional dependency hierarchy:

```
┌─────────────────────────────────────────────────────────┐
│                   PRESENTATION LAYER                    │
│     FastAPI REST API / CLI Commands / Web Dashboards    │
└────────────────────────────┬────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────┐
│                    APPLICATION LAYER                    │
│         Use Cases / Command & Query DTO Handlers        │
└────────────────────────────┬────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────┐
│                      DOMAIN LAYER                       │
│     Entities / Value Objects / Domain Services / Rules  │
└────────────────────────────┬────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────┐
│                  INFRASTRUCTURE LAYER                   │
│ SQLAlchemy ORM Repositories / SQLite DB / Broker APIs   │
└─────────────────────────────────────────────────────────┘
```

1. **Presentation Layer (`src/alphaquant/presentation/`)**
   - Handles HTTP REST requests, CLI commands, and web API serialization.
   - Delegates all business requests directly to Application Layer Use Cases.

2. **Application Layer (`src/alphaquant/application/`)**
   - Contains Use Case orchestrators (e.g. `ExecuteTradeUseCase`, `RunExperimentUseCase`).
   - Maps raw input commands to typed Command DTOs and handles application transaction boundaries.

3. **Domain Layer (`src/alphaquant/domain/` & `src/alphaquant/trading/`)**
   - Core domain business logic, entities (`Portfolio`, `Order`, `Position`), domain services, and invariant rules.
   - Absolutely zero external framework or database dependencies.

4. **Infrastructure Layer (`src/alphaquant/infrastructure/`)**
   - Implements database persistence via SQLAlchemy ORM async repositories, SQLite metadata storage, and broker API connectors.

---

## 3. Trading Core Engine & 6-Stage Decision Engine Pipeline

The **Trading Core Engine** (`src/alphaquant/trading/`) manages real-time signal generation, multi-stage pre-trade validation, risk controls, and order execution routing.

### 6-Stage Decision Engine Pipeline (`src/alphaquant/trading/decision/`)

```
Decision Engine
       │
       ▼
1. Signal Aggregator       (Group signals, decay stale signals, net score)
       │
       ▼
2. Confidence Scoring      (Consensus agreement ratio & signal weight scaling)
       │
       ▼
3. Conflict Resolution     (Neutralize opposing BUY/SELL signals via voting)
       │
       ▼
4. Market Context          (Filter by ADX, ATR, volatility regime & spread)
       │
       ▼
5. Risk Context            (Enforce position caps, cash limits & Kill Switch)
       │
       ▼
6. Execution Decision      (Generate final order directive with urgency)
```

#### Pipeline Stage Breakdown
- **Stage 1: Signal Aggregator**: Groups multi-strategy signals per symbol and applies exponential time-decay half-life ($0.5^{\frac{\Delta t}{t_{1/2}}}$).
- **Stage 2: Confidence Scoring**: Evaluates consensus agreement ratio ($60\%$) and logarithmic weight scaling ($40\%$) to assign confidence scores ($0.0$ to $1.0$).
- **Stage 3: Conflict Resolution**: Detects opposing signals (e.g. BUY vs SELL) and applies zero-exposure netting or weighted consensus voting.
- **Stage 4: Market Context**: Evaluates real-time market regimes (`TRENDING_BULL`, `TRENDING_BEAR`, `HIGH_VOLATILITY`, `RANGING`), ADX trend strength, and bid-ask spread limits.
- **Stage 5: Risk Context**: Evaluates available portfolio cash, position limits, drawdown caps, and emergency `KillSwitch` triggers.
- **Stage 6: Execution Decision**: Emits actionable `ExecutionDecision` directives (`BUY`, `SELL`, `HOLD`, `CLOSE_ALL`) with order urgency (`LOW`, `MEDIUM`, `HIGH`, `KILL`).

---

## 4. Strategy Research Laboratory Suite

The **Strategy Research Laboratory** (`src/alphaquant/domain/services/research/`) provides an end-to-end framework for reproducible strategy backtesting and statistical stress testing:

1. **Strategy Lab Orchestrator (`strategy_lab.py`)**: Manages session lifecycles, experiment execution, dataset version binding, and SHA256 reproducibility checksums.
2. **Walk-Forward Validator (`walk_forward.py`)**: Implements Rolling Window, Expanding Window, Anchored, and Purged K-Fold validation with embargo periods to prevent look-ahead bias and serial correlation leakage.
3. **Monte Carlo Simulator (`monte_carlo.py`)**: Runs 1000+ stochastic simulations using bootstrap sampling and trade reshuffling to estimate Risk of Ruin, confidence bands, and drawdown distributions.
4. **Market Regime Detector (`regime_detection.py`)**: Multi-factor classification combining Gaussian Hidden Markov Models (HMM), ADX, ATR, and volatility clustering across 9 regime states.
5. **Feature Importance Analyzer (`feature_importance.py`)**: Evaluates feature contributions via Permutation Importance, TreeSHAP, Random Forest MDI, Mutual Information, Information Gain, and stability analysis.
6. **Strategy Parameter Optimizer (`parameter_optimizer.py`)**: Optuna TPE, Bayesian Optimization, Grid Search, Random Search, MedianPruner early stopping, and SQLite study resumption.
7. **Strategy Comparator (`strategy_comparator.py`)**: Compares unlimited strategies across Sharpe, Sortino, Calmar, Profit Factor, Expectancy, Max Drawdown, CAGR, Win Rate, and Kelly Fraction.
8. **Strategy Robustness Analyzer (`robustness_analyzer.py`)**: Scores strategy robustness from 0 to 100 across 6 pillars and outputs actionable recommendations.
9. **Institutional Report Generator (`report_generator.py`)**: Produces tear-sheet research reports in HTML, PDF, and Markdown formats.

---

## 5. Quantitative Machine Learning & AI Suite

The **Machine Learning & AI Suite** (`src/alphaquant/ml/`) implements 10+ AI models for alpha forecasting, volatility prediction, and dynamic portfolio allocation:

| Model Class | Architecture / Technique | Primary Quant Use Case |
| :--- | :--- | :--- |
| **`XGBoostAlphaModel`** | Extreme Gradient Boosting Trees | Directional return forecasting |
| **`LightGBMAlphaModel`** | Fast Light Gradient Boosting | High-frequency feature interaction |
| **`CatBoostAlphaModel`** | Categorical Gradient Boosting | Categorical market feature modeling |
| **`RandomForestAlphaModel`** | Random Forest Regressor/Classifier | Non-linear ensemble alpha prediction |
| **`RidgeLassoAlphaModel`** | ElasticNet Regularized Linear | Multi-collinear factor modeling |
| **`LSTMRecurrentAlphaModel`** | Recurrent Neural Network (LSTM/GRU) | Time-series sequence forecasting |
| **`TransformerAlphaModel`** | Multi-Head Self-Attention Transformer | Long-range temporal pattern attention |
| **`GARCHVolatilityModel`** | GARCH(1,1) Heteroskedasticity | Volatility cluster & risk forecasting |
| **`ReinforcementLearningAgent`** | Deep Q-Learning / Policy Gradient | Dynamic portfolio allocation agent |
| **`EnsembleAlphaStacker`** | Meta-Learning Stacking Ensemble | Combines all base AI models |

---

## 6. Mandated Software Engineering Rules

All developers working on Project AlphaQuant AI must strictly adhere to the following 17 engineering directives:

1. **Never simplify the architecture**: Always implement production-grade Clean Architecture and SOLID abstractions.
2. **Never skip error handling**: Explicitly catch, log, and handle all failure modes.
3. **Never leave TODO placeholders**: Write 100% complete, fully implemented code files.
4. **Never omit type hints**: Every function signature and class attribute must be fully typed.
5. **Follow SOLID principles**: Single Responsibility, Open/Closed, Liskov Substitution, Interface Segregation, Dependency Inversion.
6. **Follow Clean Architecture**: Maintain strict unidirectional dependency boundaries.
7. **Use Python 3.12**: Leverage modern Python 3.12 features (e.g. `slots=True`, generic type syntax).
8. **Follow PEP8**: Enforce clean line lengths, formatting, and naming conventions.
9. **Use SQLAlchemy ORM**: Use async SQLAlchemy ORM models for all database persistence.
10. **Use pandas**: Standardize time-series data structures around pandas DataFrames and Series.
11. **Every public function must have a docstring**: Provide clear Google/Sphinx style docstrings.
12. **Every module must be independently testable**: Ensure modular, decoupled test execution.
13. **Explain the design before writing code**: Document architectural decisions prior to code implementation.
14. **Produce complete files**: Never output partial snippets or incomplete classes.
15. **Handle long responses gracefully**: Stop naturally and specify remaining files when output bounds are reached.
16. **Never rewrite files from previous batches unless explicitly requested**: Preserve stable legacy files.
17. **Preserve compatibility**: Ensure backwards compatibility across all generated packages.

---

## 7. Testing & Verification Standards

Project AlphaQuant AI requires 100% clean test execution prior to any release or commit.

### Test Execution Commands

```bash
# Activate Virtual Environment
source /home/martins/AlphaQuant-AI/.venv/bin/activate

# Execute Full Unit Test Suite
PYTHONPATH=src .venv/bin/python -m pytest tests/unit/ -v --tb=short

# Execute Research Laboratory Test Suite
PYTHONPATH=src .venv/bin/python -m pytest tests/unit/domain/services/research/ -v

# Execute Trading Core & Decision Pipeline Test Suite
PYTHONPATH=src .venv/bin/python -m pytest tests/unit/trading/ -v

# Execute Machine Learning & AI Test Suite
PYTHONPATH=src .venv/bin/python -m pytest tests/unit/ml/ -v

# Execute Presentation API Integration Test Suite
PYTHONPATH=src .venv/bin/python -m pytest tests/unit/presentation/ -v
```

---

## 8. Version Control & Release Guidelines

- **Branch Management**: All feature developments occur on `feature/*` or `research/*` branches before merging into `master`.
- **Git Commit Convention**: Use clear, milestone-based commit messages (e.g. `git commit -m "Phase 1 complete - Trading Core Architecture"`).
- **Git Tagging Standard**: Tag release milestones using semantic versioning:
  ```bash
  git add .
  git commit -m "Phase 1 complete - Trading Core Architecture"
  git tag -f v0.1.0
  ```
