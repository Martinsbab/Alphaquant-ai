# AlphaQuant AI

**AlphaQuant AI** is a quantitative trading platform under integration, built with Python 3.12+ using clean architecture principles. It is not production-ready or authorized for live trading.

## RC1 integration status

This repository is under staging/paper integration. Trading orders, engine
controls and market/order/position WebSockets currently return unavailable
responses; they are not connected to authenticated execution or authoritative
account data. Do not use this branch for live trading. See
[RC1 implementation status](docs/RC1_IMPLEMENTATION_STATUS.md).

## 🏗️ Architecture

```
AlphaQuant AI
├── src/alphaquant/
│   ├── domain/           # Core domain models, entities, value objects, domain services
│   ├── application/      # Application services, use cases, commands, queries, DTOs
│   ├── infrastructure/   # External adapters (DB, APIs, messaging, persistence)
│   ├── presentation/     # API (FastAPI), CLI, Web interfaces
│   ├── config/           # Configuration management
│   └── shared/           # Shared kernel, utilities, exceptions, constants
├── tests/
├── scripts/
├── docs/
└── configs/
```

### ⚡ 8-Stage Backtesting Architecture

```
Market Data
      ↓
Strategy
      ↓
Risk Engine
      ↓
Order Generation
      ↓
Execution Simulator
      ↓
Broker Simulator
      ↓
Portfolio
      ↓
Performance Analytics
```

## 🚀 Features

- **Quantitative Strategies**: Factor investing, statistical arbitrage, momentum, mean reversion, ML-based strategies
- **Portfolio Optimization**: Mean-variance, risk parity, Black-Litterman, HRP, ML-enhanced optimization
- **Risk Management**: VaR, CVaR, factor risk, stress testing, scenario analysis
- **Backtesting Engine**: Vectorized (vectorbt) and event-driven (Backtrader) backtesting
- **Market Data**: Multi-source (Yahoo Finance, CCXT, custom providers), real-time & historical
- **ML/AI Integration**: Feature engineering, model training, hyperparameter optimization (Optuna), model serving
- **Risk Management**: VaR, CVaR, factor risk models, stress testing, scenario analysis
- **Portfolio Optimization**: Mean-variance, risk parity, Black-Litterman, HRP, ML-enhanced
- **Backtesting**: Vectorized (vectorbt) and event-driven (Backtrader) engines
- **API**: FastAPI-based REST API with WebSocket support for real-time data
- **CLI**: Rich CLI for backtesting, strategy development, portfolio management
- **Observability**: OpenTelemetry, Prometheus, structured logging (Loguru + structlog)
- **Configuration**: Pydantic Settings with environment-based configuration

## 🛠️ Tech Stack

| Category | Technology |
|----------|------------|
| Language | Python 3.12+ |
| API Framework | FastAPI 0.111+ |
| Database | PostgreSQL (asyncpg), SQLAlchemy 2.0+ |
| Cache/Queue | Redis 5.0+, Celery 5.3+ |
| Message Queue | Apache Kafka (aiokafka) |
| ML/AI | scikit-learn, LightGBM, XGBoost, Optuna, PyTorch (optional) |
| Quant Libraries | pandas, NumPy, SciPy, TA-Lib, vectorbt, Backtrader, empyrical, pyfolio-reloaded, quantstats |
| Data Sources | yfinance, CCXT (100+ exchanges) |
| API/Validation | Pydantic 2.8+, Pydantic Settings |
| Testing | pytest, pytest-asyncio, pytest-cov, pytest-benchmark |
| Linting/Formatting | Ruff, Black, isort, mypy |
| Logging | Loguru + structlog + python-json-logger |
| Observability | OpenTelemetry, Prometheus Client, Grafana |
| CLI | Typer, Rich |
| Config | Pydantic Settings, python-dotenv, PyYAML, TOML |

## 📦 Installation

### Prerequisites

- Python 3.12+
- PostgreSQL 15+
- Redis 7+
- (Optional) Apache Kafka 3.6+

### Development Setup

```bash
# Clone the repository
git clone https://github.com/alphaquant/alphaquant-ai.git
cd alphaquant-ai

# Create virtual environment
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# Install dependencies
pip install -e ".[dev]"

# Install pre-commit hooks
pre-commit install

# Copy environment template
cp .env.example .env
# Edit .env with your configuration

# Run database migrations
alembic upgrade head

# Start development server
alphaquant-api serve --reload
```

### Docker Setup

```bash
# Build and start all services
docker-compose -f docker-compose.yml up -d

# View logs
docker-compose logs -f api

# Run migrations
docker-compose exec api alembic upgrade head
```

## ⚙️ Configuration

Configuration is managed via environment variables and `.env` files. See `.env.example` for all available options.

### Environment Files

- `.env.local` - Local development (gitignored)
- `.env.development` - Development environment
- `.env.staging` - Staging environment
- `.env.production` - Production environment

### Key Settings

| Variable | Description | Default |
|----------|-------------|---------|
| `APP_ENV` | Environment (local/development/staging/production) | `local` |
| `APP_DEBUG` | Enable debug mode | `false` |
| `DATABASE_URL` | PostgreSQL connection string | `postgresql+asyncpg://...` |
| `REDIS_URL` | Redis connection string | `redis://localhost:6379/0` |
| `KAFKA_BOOTSTRAP_SERVERS` | Kafka bootstrap servers | `localhost:9092` |
| `SECRET_KEY` | JWT secret key | Required in production |
| `LOG_LEVEL` | Logging level | `INFO` |
| `LOG_FORMAT` | Log format (json/text) | `json` |

## 🏃 Running the Application

### API Server

```bash
# Development
alphaquant-api serve --reload --host 0.0.0.0 --port 8000

# Production
alphaquant-api serve --host 0.0.0.0 --port 8000 --workers 4
```

### CLI Commands

```bash
# Run backtest
alphaquant-cli backtest run --strategy momentum --symbols AAPL,MSFT,GOOGL --start 2023-01-01 --end 2024-01-01

# Optimize portfolio
alphaquant-cli portfolio optimize --method mean_variance --symbols AAPL,MSFT,GOOGL --risk-free-rate 0.02

# Run strategy optimization
alphaquant-cli strategy optimize --strategy momentum --param-grid '{"lookback": [10, 20, 30], "threshold": [0.01, 0.02]}'

# Download market data
alphaquant-cli data download --source yfinance --symbols AAPL,MSFT --start 2023-01-01 --end 2024-01-01
```

### Background Workers

```bash
# Start Celery worker
alphaquant-worker start --concurrency 4 --queues backtest,optimization,data

# Start Celery beat (scheduler)
alphaquant-scheduler start

# Monitor with Flower
alphaquant-flower start --port 5555
```

## 🧪 Testing

```bash
# Run all tests
pytest

# Run unit tests only
pytest tests/unit -v

# Run integration tests
pytest tests/integration -v

# Run with coverage
pytest --cov=alphaquant --cov-report=html

# Run performance tests
pytest tests/performance -v --benchmark-only
```

## 📊 API Documentation

Once the server is running:

- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc
- **OpenAPI JSON**: http://localhost:8000/openapi.json

## 📁 Project Structure Details

### Domain Layer (`src/alphaquant/domain/`)

```
domain/
├── models/           # Pydantic models for domain concepts
├── entities/         # Domain entities with identity
├── value_objects/    # Immutable value objects
├── services/         # Domain services (business logic)
├── events/           # Domain events
├── exceptions/       # Domain exceptions
└── ports/            # Port interfaces (repository, external services)
```

### Application Layer (`src/alphaquant/application/`)

```
application/
├── services/         # Application services
├── commands/         # Command handlers (CQRS)
├── queries/          # Query handlers (CQRS)
├── dtos/             # Data Transfer Objects
├── ports/            # Application ports
└── use_cases/        # Use case implementations
```

### Infrastructure Layer (`src/alphaquant/infrastructure/`)

```
infrastructure/
├── data/             # Data providers (market data, alternative data)
├── repositories/     # Repository implementations
├── external/         # External service adapters (exchanges, data vendors)
├── config/           # Infrastructure configuration
├── messaging/        # Message queue implementations
└── persistence/      # Database, cache implementations
```

### Presentation Layer (`src/alphaquant/presentation/`)

```
presentation/
├── api/              # FastAPI application
│   ├── routes/       # API routes
│   ├── schemas/      # Request/response schemas
│   ├── middleware/   # Custom middleware
│   └── dependencies/ # FastAPI dependencies
├── cli/              # Typer CLI application
│   ├── commands/     # CLI commands
│   └── formatters/   # Output formatters
└── web/              # Web UI (optional)
```

## 🔧 Development

### Code Quality

```bash
# Format code
ruff format src tests
black src tests
isort src tests

# Lint code
ruff check src tests
mypy src tests

# Run pre-commit hooks
pre-commit run --all-files
```

### Type Checking

```bash
mypy src/alphaquant --strict
```

### Database Migrations

```bash
# Create new migration
alembic revision --autogenerate -m "description"

# Apply migrations
alembic upgrade head

# Rollback
alembic downgrade -1
```

## 📈 Monitoring & Observability

- **Metrics**: Prometheus metrics at `/metrics`
- **Tracing**: OpenTelemetry traces exported to OTLP endpoint
- **Logging**: Structured JSON logs with Loguru + structlog
- **Health Checks**: `/health` and `/health/ready` endpoints

## 🔐 Security

- JWT-based authentication with RS256
- API key management for service-to-service communication
- Rate limiting on API endpoints
- Input validation with Pydantic
- SQL injection prevention via SQLAlchemy ORM
- Secrets management via environment variables / Vault

## 📝 License

MIT License - see [LICENSE](LICENSE) for details.

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'feat: add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📞 Support

- Documentation: https://docs.alphaquant.ai
- Issues: https://github.com/alphaquant/alphaquant-ai/issues
- Discussions: https://github.com/alphaquant/alphaquant-ai/discussions
- Email: support@alphaquant.ai

---

**AlphaQuant AI** - Empowering Quantitative Finance with AI
