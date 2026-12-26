"""
AlphaQuant AI - Settings Configuration

Centralized configuration management using Pydantic Settings.
Supports environment variables, .env files, and YAML/TOML config files.
"""

from __future__ import annotations

from typing import Literal, Optional
from pathlib import Path
from functools import lru_cache
from decimal import Decimal

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic.types import SecretStr

from alphaquant.shared.kernel.constants import (
    DEFAULT_CURRENCY,
    DEFAULT_EXCHANGE,
    DEFAULT_LOOKBACK_DAYS,
    DEFAULT_RISK_FREE_RATE,
    DEFAULT_COMMISSION_RATE,
    DEFAULT_SLIPPAGE_RATE,
    MAX_POSITION_SIZE_PCT,
    MAX_PORTFOLIO_LEVERAGE,
    DEFAULT_REQUEST_TIMEOUT,
    DEFAULT_MAX_RETRIES,
    DEFAULT_RETRY_BACKOFF,
    DEFAULT_LOG_LEVEL,
    DEFAULT_LOG_FORMAT,
    DEFAULT_KAFKA_BOOTSTRAP_SERVERS,
    DEFAULT_KAFKA_CONSUMER_GROUP,
    DEFAULT_KAFKA_AUTO_OFFSET_RESET,
    DEFAULT_KAFKA_ENABLE_AUTO_COMMIT,
    DEFAULT_METRICS_PORT,
    DEFAULT_HEALTH_CHECK_INTERVAL,
    DEFAULT_POOL_SIZE,
    DEFAULT_MAX_OVERFLOW,
    DEFAULT_POOL_TIMEOUT,
    DEFAULT_POOL_RECYCLE,
    DEFAULT_ECHO_SQL,
    DEFAULT_CACHE_TTL_SECONDS,
    MARKET_DATA_CACHE_TTL,
    REFERENCE_DATA_CACHE_TTL,
    FUNDAMENTAL_DATA_CACHE_TTL,
    ENABLE_BACKTESTING,
    ENABLE_LIVE_TRADING,
    ENABLE_PAPER_TRADING,
    ENABLE_ML_TRAINING,
    ENABLE_OPTIMIZATION,
    ENABLE_RISK_MANAGEMENT,
    ENABLE_ALTERNATIVE_DATA,
    TIMEZONE_NY,
    TIMEZONE_UTC,
)


class DatabaseSettings(BaseSettings):
    """Database connection settings."""

    model_config = SettingsConfigDict(env_prefix="DATABASE_")

    url: str = Field(
        default="postgresql+asyncpg://postgres:postgres@localhost:5432/alphaquant",
        description="Database connection URL",
    )
    pool_size: int = Field(default=DEFAULT_POOL_SIZE, ge=1, le=100, description="Connection pool size")
    max_overflow: int = Field(default=DEFAULT_MAX_OVERFLOW, ge=0, le=50, description="Max overflow connections")
    pool_timeout: int = Field(default=DEFAULT_POOL_TIMEOUT, ge=1, le=300, description="Pool timeout in seconds")
    pool_recycle: int = Field(default=DEFAULT_POOL_RECYCLE, ge=60, le=7200, description="Pool recycle in seconds")
    echo: bool = Field(default=DEFAULT_ECHO_SQL, description="Echo SQL queries")
    echo_pool: bool = Field(default=False, description="Echo pool events")
    connect_timeout: int = Field(default=10, ge=1, le=60, description="Connection timeout in seconds")
    command_timeout: int = Field(default=30, ge=1, le=300, description="Command timeout in seconds")

    @field_validator("url")
    @classmethod
    def validate_url(cls, v: str) -> str:
        if not v.startswith(("postgresql+asyncpg://", "postgresql://")):
            raise ValueError("Database URL must be postgresql+asyncpg:// or postgresql://")
        return v


class RedisSettings(BaseSettings):
    """Redis connection settings."""

    model_config = SettingsConfigDict(env_prefix="REDIS_")

    url: str = Field(default="redis://localhost:6379/0", description="Redis connection URL")
    max_connections: int = Field(default=50, ge=1, le=500, description="Max connections in pool")
    socket_timeout: int = Field(default=5, ge=1, le=60, description="Socket timeout in seconds")
    socket_connect_timeout: int = Field(default=5, ge=1, le=60, description="Socket connect timeout")
    socket_keepalive: bool = Field(default=True, description="Enable socket keepalive")
    health_check_interval: int = Field(default=30, ge=1, le=300, description="Health check interval")
    retry_on_timeout: bool = Field(default=True, description="Retry on timeout")
    decode_responses: bool = Field(default=True, description="Decode responses as strings")
    default_ttl: int = Field(default=DEFAULT_CACHE_TTL_SECONDS, description="Default TTL in seconds")


class KafkaSettings(BaseSettings):
    """Kafka connection settings."""

    model_config = SettingsConfigDict(env_prefix="KAFKA_")

    bootstrap_servers: str = Field(default=DEFAULT_KAFKA_BOOTSTRAP_SERVERS, description="Kafka bootstrap servers")
    consumer_group: str = Field(default=DEFAULT_KAFKA_CONSUMER_GROUP, description="Consumer group ID")
    auto_offset_reset: Literal["earliest", "latest", "none"] = Field(
        default=DEFAULT_KAFKA_AUTO_OFFSET_RESET, description="Auto offset reset policy"
    )
    enable_auto_commit: bool = Field(default=DEFAULT_KAFKA_ENABLE_AUTO_COMMIT, description="Enable auto commit")
    auto_commit_interval_ms: int = Field(default=5000, description="Auto commit interval in ms")
    session_timeout_ms: int = Field(default=30000, description="Session timeout in ms")
    heartbeat_interval_ms: int = Field(default=10000, description="Heartbeat interval in ms")
    max_poll_records: int = Field(default=500, description="Max records per poll")
    max_poll_interval_ms: int = Field(default=300000, description="Max poll interval in ms")
    security_protocol: Literal["PLAINTEXT", "SSL", "SASL_PLAINTEXT", "SASL_SSL"] = Field(
        default="PLAINTEXT", description="Security protocol"
    )
    sasl_mechanism: Optional[str] = Field(default=None, description="SASL mechanism")
    sasl_username: Optional[str] = Field(default=None, description="SASL username")
    sasl_password: Optional[SecretStr] = Field(default=None, description="SASL password")
    ssl_cafile: Optional[str] = Field(default=None, description="SSL CA file path")
    ssl_certfile: Optional[str] = Field(default=None, description="SSL cert file path")
    ssl_keyfile: Optional[str] = Field(default=None, description="SSL key file path")


class APISettings(BaseSettings):
    """API server settings."""

    model_config = SettingsConfigDict(env_prefix="API_")

    host: str = Field(default="0.0.0.0", description="API host")
    port: int = Field(default=8000, ge=1, le=65535, description="API port")
    workers: int = Field(default=1, ge=1, le=32, description="Number of workers")
    reload: bool = Field(default=False, description="Enable auto-reload")
    debug: bool = Field(default=False, description="Enable debug mode")
    title: str = Field(default="AlphaQuant AI API", description="API title")
    version: str = Field(default="0.1.0", description="API version")
    description: str = Field(default="Quantitative Trading Platform API", description="API description")
    docs_url: Optional[str] = Field(default="/docs", description="Swagger docs URL")
    redoc_url: Optional[str] = Field(default="/redoc", description="ReDoc URL")
    openapi_url: Optional[str] = Field(default="/openapi.json", description="OpenAPI JSON URL")
    cors_origins: list[str] = Field(default_factory=lambda: ["http://localhost:8000", "http://127.0.0.1:8000"], description="CORS allowed origins")
    cors_allow_credentials: bool = Field(default=False, description="CORS allow credentials")
    cors_allow_methods: list[str] = Field(default=["*"], description="CORS allowed methods")
    cors_allow_headers: list[str] = Field(default=["*"], description="CORS allowed headers")
    rate_limit_per_second: int = Field(default=10, ge=1, description="Rate limit per second")
    rate_limit_per_minute: int = Field(default=100, ge=1, description="Rate limit per minute")
    request_timeout: int = Field(default=DEFAULT_REQUEST_TIMEOUT, ge=1, le=300, description="Request timeout")
    max_request_size: int = Field(default=10 * 1024 * 1024, description="Max request size in bytes")


class LoggingSettings(BaseSettings):
    """Logging configuration settings."""

    model_config = SettingsConfigDict(env_prefix="LOG_")

    level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = Field(
        default=DEFAULT_LOG_LEVEL, description="Log level"
    )
    format: Literal["json", "text"] = Field(default=DEFAULT_LOG_FORMAT, description="Log format")
    console_enabled: bool = Field(default=True, description="Enable console logging")
    console_colorize: bool = Field(default=True, description="Colorize console logs")
    file_enabled: bool = Field(default=False, description="Enable file logging")
    file_path: Optional[Path] = Field(default=None, description="Log file path")
    file_rotation: str = Field(default="100 MB", description="Log file rotation threshold")
    file_retention: str = Field(default="10 days", description="Log file retention period")
    file_compression: str = Field(default="gz", description="Log file compression format")
    file_enqueue: bool = Field(default=True, description="Enqueue log messages asynchronously")
    error_file_enabled: bool = Field(default=False, description="Enable separate error log file")
    error_file_path: Optional[Path] = Field(default=None, description="Error log file path")
    syslog_enabled: bool = Field(default=False, description="Enable syslog logging")
    syslog_host: str = Field(default="localhost", description="Syslog host")
    syslog_port: int = Field(default=514, description="Syslog port")
    intercept_stdlib: bool = Field(default=True, description="Intercept standard library logging")
    backtrace: bool = Field(default=True, description="Enable backtrace in logs")
    diagnose: bool = Field(default=True, description="Enable diagnose in logs")
    file_max_size: int = Field(default=100 * 1024 * 1024, description="Max log file size in bytes")
    file_max_files: int = Field(default=10, description="Max number of log files")
    json_include_fields: list[str] = Field(
        default=["timestamp", "level", "logger", "message", "module", "function", "line"],
        description="Fields to include in JSON logs",
    )
    structlog_processors: list[str] = Field(
        default=[
            "structlog.processors.add_log_level",
            "structlog.processors.TimeStamper(fmt=iso)",
            "structlog.processors.format_exc_info",
            "structlog.processors.UnicodeDecoder()",
            "structlog.processors.JSONRenderer()",
        ],
        description="Structlog processors",
    )
    loguru_format: str = Field(
        default="<green>{time:YYYY-MM-DD HH:mm:ss.SSS}</green> | <level>{level: <8}</level> | "
        "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>",
        description="Loguru format string",
    )


class MonitoringSettings(BaseSettings):
    """Monitoring and observability settings."""

    model_config = SettingsConfigDict(env_prefix="MONITORING_")

    enabled: bool = Field(default=True, description="Enable monitoring")
    metrics_port: int = Field(default=DEFAULT_METRICS_PORT, ge=1, le=65535, description="Metrics port")
    metrics_path: str = Field(default="/metrics", description="Metrics endpoint path")
    health_check_interval: int = Field(default=DEFAULT_HEALTH_CHECK_INTERVAL, ge=1, le=300, description="Health check interval")
    tracing_enabled: bool = Field(default=True, description="Enable distributed tracing")
    tracing_service_name: str = Field(default="alphaquant-api", description="Service name for tracing")
    tracing_endpoint: Optional[str] = Field(default=None, description="OTLP tracing endpoint")
    tracing_sample_rate: float = Field(default=1.0, ge=0.0, le=1.0, description="Trace sample rate")
    profiling_enabled: bool = Field(default=False, description="Enable profiling")
    profiling_port: int = Field(default=8080, ge=1, le=65535, description="Profiling port")


class FeatureFlags(BaseSettings):
    """Feature flags for enabling/disabling functionality."""

    model_config = SettingsConfigDict(env_prefix="FEATURE_")

    backtesting: bool = Field(default=ENABLE_BACKTESTING, description="Enable backtesting")
    live_trading: bool = Field(default=ENABLE_LIVE_TRADING, description="Enable live trading")
    paper_trading: bool = Field(default=ENABLE_PAPER_TRADING, description="Enable paper trading")
    ml_training: bool = Field(default=ENABLE_ML_TRAINING, description="Enable ML training")
    optimization: bool = Field(default=ENABLE_OPTIMIZATION, description="Enable optimization")
    risk_management: bool = Field(default=ENABLE_RISK_MANAGEMENT, description="Enable risk management")
    alternative_data: bool = Field(default=ENABLE_ALTERNATIVE_DATA, description="Enable alternative data")
    real_time_data: bool = Field(default=True, description="Enable real-time data")
    portfolio_rebalancing: bool = Field(default=True, description="Enable portfolio rebalancing")
    signal_generation: bool = Field(default=True, description="Enable signal generation")
    strategy_execution: bool = Field(default=True, description="Enable strategy execution")


class SecuritySettings(BaseSettings):
    """Security and authentication settings."""

    model_config = SettingsConfigDict(env_prefix="SECURITY_")

    secret_key: SecretStr = Field(default=SecretStr("dev-secret-change-in-production"), description="JWT secret key")
    algorithm: Literal["HS256"] = Field(default="HS256", description="JWT algorithm")
    access_token_expire_minutes: int = Field(default=30, ge=1, le=1440, description="Access token expiry")
    refresh_token_expire_days: int = Field(default=7, ge=1, le=30, description="Refresh token expiry")
    api_key_header: str = Field(default="X-API-Key", description="API key header name")
    api_key_prefix: str = Field(default="aq_", description="API key prefix")
    password_min_length: int = Field(default=12, ge=8, description="Minimum password length")
    password_require_uppercase: bool = Field(default=True, description="Require uppercase")
    password_require_lowercase: bool = Field(default=True, description="Require lowercase")
    password_require_digits: bool = Field(default=True, description="Require digits")
    password_require_symbols: bool = Field(default=True, description="Require symbols")
    bcrypt_rounds: int = Field(default=12, ge=4, le=31, description="Bcrypt rounds")
    allowed_hosts: list[str] = Field(default=["*"], description="Allowed hosts")
    trusted_proxies: list[str] = Field(default=[], description="Trusted proxy IPs")


class DataProviderSettings(BaseSettings):
    """Market data provider settings."""

    model_config = SettingsConfigDict(env_prefix="DATA_")

    default_provider: Literal["yfinance", "ccxt", "polygon", "alpaca", "ibkr", "custom"] = Field(
        default="yfinance", description="Default data provider"
    )
    cache_ttl: int = Field(default=MARKET_DATA_CACHE_TTL, description="Market data cache TTL")
    reference_cache_ttl: int = Field(default=REFERENCE_DATA_CACHE_TTL, description="Reference data cache TTL")
    fundamental_cache_ttl: int = Field(default=FUNDAMENTAL_DATA_CACHE_TTL, description="Fundamental data cache TTL")
    max_retries: int = Field(default=DEFAULT_MAX_RETRIES, ge=0, le=10, description="Max retries")
    retry_backoff: float = Field(default=DEFAULT_RETRY_BACKOFF, ge=0.1, le=60.0, description="Retry backoff")
    request_timeout: int = Field(default=DEFAULT_REQUEST_TIMEOUT, ge=1, le=300, description="Request timeout")
    rate_limit_per_second: int = Field(default=10, ge=1, le=1000, description="Rate limit per second")
    symbols: list[str] = Field(default=[], description="Pre-loaded symbols")
    exchanges: list[str] = Field(default=["NASDAQ", "NYSE", "AMEX"], description="Supported exchanges")


class ExchangeSettings(BaseSettings):
    """Exchange connection settings."""

    model_config = SettingsConfigDict(env_prefix="EXCHANGE_")

    default_exchange: str = Field(default=DEFAULT_EXCHANGE, description="Default exchange")
    supported_exchanges: list[str] = Field(default=[], description="Supported exchanges")
    ccxt_rate_limit: int = Field(default=1000, description="CCXT rate limit (ms)")
    ccxt_enable_rate_limit: bool = Field(default=True, description="Enable CCXT rate limiting")
    ccxt_timeout: int = Field(default=30000, description="CCXT timeout (ms)")
    sandbox_mode: bool = Field(default=True, description="Use sandbox/testnet mode")


class BrokerSettings(BaseSettings):
    """Broker connection settings."""

    model_config = SettingsConfigDict(env_prefix="BROKER_")

    default_broker: Literal["alpaca", "ibkr", "interactive_brokers", "td_ameritrade", "binance", "custom"] = Field(
        default="alpaca", description="Default broker"
    )
    paper_trading: bool = Field(default=True, description="Use paper trading")
    api_key: Optional[SecretStr] = Field(default=None, description="Broker API key")
    api_secret: Optional[SecretStr] = Field(default=None, description="Broker API secret")
    base_url: Optional[str] = Field(default=None, description="Broker base URL")
    account_id: Optional[str] = Field(default=None, description="Broker account ID")
    max_order_size: Decimal = Field(default=Decimal("1000000"), description="Max order size")
    max_orders_per_second: int = Field(default=10, description="Max orders per second")


class BacktestSettings(BaseSettings):
    """Backtesting engine settings."""

    model_config = SettingsConfigDict(env_prefix="BACKTEST_")

    default_engine: Literal["vectorbt", "backtrader", "custom"] = Field(default="vectorbt", description="Default engine")
    default_commission: Decimal = Field(default=DEFAULT_COMMISSION_RATE, description="Default commission rate")
    default_slippage: Decimal = Field(default=DEFAULT_SLIPPAGE_RATE, description="Default slippage rate")
    default_slippage_model: Literal["fixed", "linear", "square_root", "volume_weighted"] = Field(
        default="linear", description="Default slippage model"
    )
    risk_free_rate: Decimal = Field(default=DEFAULT_RISK_FREE_RATE, description="Risk-free rate")
    benchmark_symbol: str = Field(default="SPY", description="Benchmark symbol")
    max_lookback_days: int = Field(default=DEFAULT_LOOKBACK_DAYS * 10, description="Max lookback days")
    min_data_points: int = Field(default=30, description="Minimum data points required")
    parallel_workers: int = Field(default=4, ge=1, le=32, description="Parallel workers")
    cache_results: bool = Field(default=True, description="Cache backtest results")


class OptimizationSettings(BaseSettings):
    """Optimization settings."""

    model_config = SettingsConfigDict(env_prefix="OPTIMIZATION_")

    default_method: Literal["grid", "random", "bayesian", "genetic", "optuna"] = Field(default="optuna", description="Default method")
    default_n_trials: int = Field(default=100, ge=1, le=10000, description="Default number of trials")
    default_timeout: int = Field(default=3600, ge=60, le=86400, description="Default timeout in seconds")
    n_jobs: int = Field(default=4, ge=1, le=32, description="Parallel jobs")
    study_name_prefix: str = Field(default="alphaquant", description="Optuna study prefix")
    storage_url: Optional[str] = Field(default=None, description="Optuna storage URL")
    sampler: Literal["tpe", "cmaes", "random", "grid"] = Field(default="tpe", description="Optuna sampler")
    pruner: Literal["median", "percentile", "successive_halving", "hyperband", "none"] = Field(
        default="median", description="Optuna pruner"
    )


class MLSettings(BaseSettings):
    """Machine learning settings."""

    model_config = SettingsConfigDict(env_prefix="ML_")

    enabled: bool = Field(default=True, description="Enable ML")
    models_dir: Path = Field(default=Path("./models"), description="Models directory")
    experiments_dir: Path = Field(default=Path("./experiments"), description="Experiments directory")
    default_framework: Literal["sklearn", "lightgbm", "xgboost", "pytorch", "tensorflow"] = Field(
        default="lightgbm", description="Default framework"
    )
    max_training_time: int = Field(default=3600, description="Max training time (seconds)")
    default_cv_folds: int = Field(default=5, ge=2, le=20, description="Default CV folds")
    default_test_size: float = Field(default=0.2, ge=0.1, le=0.5, description="Default test size")
    random_state: int = Field(default=42, description="Random state")
    feature_selection: bool = Field(default=True, description="Enable feature selection")
    hyperparameter_tuning: bool = Field(default=True, description="Enable hyperparameter tuning")


class Settings(BaseSettings):
    """Main application settings."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
        env_nested_delimiter="__",
    )

    # Environment
    env: Literal["local", "development", "staging", "production"] = Field(default="local", description="Environment")
    debug: bool = Field(default=False, description="Debug mode")
    testing: bool = Field(default=False, description="Testing mode")

    # Application
    app_name: str = Field(default="AlphaQuant AI", description="Application name")
    app_version: str = Field(default="0.1.0", description="Application version")
    api_version: str = Field(default="v1", description="API version")
    timezone: str = Field(default=TIMEZONE_UTC, description="Application timezone")
    trading_timezone: str = Field(default=TIMEZONE_NY, description="Trading timezone")

    # Sub-settings
    database: DatabaseSettings = Field(default_factory=DatabaseSettings)
    redis: RedisSettings = Field(default_factory=RedisSettings)
    kafka: KafkaSettings = Field(default_factory=KafkaSettings)
    api: APISettings = Field(default_factory=APISettings)
    logging: LoggingSettings = Field(default_factory=LoggingSettings)
    monitoring: MonitoringSettings = Field(default_factory=MonitoringSettings)
    features: FeatureFlags = Field(default_factory=FeatureFlags)
    security: SecuritySettings = Field(default_factory=SecuritySettings)
    data: DataProviderSettings = Field(default_factory=DataProviderSettings)
    exchange: ExchangeSettings = Field(default_factory=ExchangeSettings)
    broker: BrokerSettings = Field(default_factory=BrokerSettings)
    backtest: BacktestSettings = Field(default_factory=BacktestSettings)
    optimization: OptimizationSettings = Field(default_factory=OptimizationSettings)
    ml: MLSettings = Field(default_factory=MLSettings)

    @model_validator(mode="after")
    def validate_settings(self) -> Settings:
        """Validate cross-field constraints."""
        if self.env == "production" and self.debug:
            raise ValueError("Debug mode cannot be enabled in production")
        if self.env in ("staging", "production"):
            secret = self.security.secret_key.get_secret_value()
            if len(secret) < 32 or secret.startswith(("dev-secret", "REPLACE_", "change-me")):
                raise ValueError("A strong secret key is required in staging and production")
            if "*" in self.api.cors_origins:
                raise ValueError("Explicit CORS origins are required in staging and production")
        if self.api.cors_allow_credentials and "*" in self.api.cors_origins:
            raise ValueError("Credentialed CORS cannot use a wildcard origin")
        return self

    @property
    def is_production(self) -> bool:
        """Check if environment is production."""
        return self.env == "production"

    @property
    def is_development(self) -> bool:
        """Check if environment is development/local."""
        return self.env in ("local", "development")

    @property
    def is_testing(self) -> bool:
        """Check if environment is testing."""
        return self.testing


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()


AppSettings = Settings
settings = get_settings()

__all__ = [
    "Settings",
    "AppSettings",
    "settings",
    "get_settings",
    "DatabaseSettings",
    "RedisSettings",
    "KafkaSettings",
    "APISettings",
    "LoggingSettings",
    "MonitoringSettings",
    "FeatureFlags",
    "SecuritySettings",
    "DataProviderSettings",
    "ExchangeSettings",
    "BrokerSettings",
    "BacktestSettings",
    "OptimizationSettings",
    "MLSettings",
]
