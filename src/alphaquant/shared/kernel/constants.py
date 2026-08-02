"""
AlphaQuant AI - Shared Kernel Constants

Centralized constants for the AlphaQuant AI platform.
"""

from __future__ import annotations

from decimal import Decimal
from datetime import time, timezone
import pendulum

# --- Precision Constants ---

DECIMAL_PRECISION: int = 8
PRICE_PRECISION: int = 8
QUANTITY_PRECISION: int = 8
PERCENTAGE_PRECISION: int = 6
BASIS_POINT_PRECISION: int = 4

# --- Default Values ---

DEFAULT_CURRENCY: str = "USD"
DEFAULT_EXCHANGE: str = "NASDAQ"
MAX_SYMBOL_LENGTH: int = 20

# --- Price & Quantity Limits ---

MIN_PRICE: Decimal = Decimal("0.00000001")
MAX_PRICE: Decimal = Decimal("1000000.00000000")
MIN_QUANTITY: Decimal = Decimal("0.00000001")
MAX_QUANTITY: Decimal = Decimal("1000000000.00000000")

# --- Trading Hours (US Eastern Time) ---

TRADING_HOURS_START: time = time(9, 30, tzinfo=timezone.utc)  # 9:30 AM ET
TRADING_HOURS_END: time = time(16, 0, tzinfo=timezone.utc)  # 4:00 PM ET
PRE_MARKET_START: time = time(4, 0, tzinfo=timezone.utc)  # 4:00 AM ET
AFTER_HOURS_END: time = time(20, 0, tzinfo=timezone.utc)  # 8:00 PM ET

# --- Timezones ---

TIMEZONE_UTC: str = "UTC"
TIMEZONE_NY: str = "America/New_York"
TIMEZONE_LONDON: str = "Europe/London"
TIMEZONE_TOKYO: str = "Asia/Tokyo"
TIMEZONE_HONG_KONG: str = "Asia/Hong_Kong"
TIMEZONE_SYDNEY: str = "Australia/Sydney"

# --- Default Parameters ---

DEFAULT_LOOKBACK_DAYS: int = 252  # 1 trading year
MAX_LOOKBACK_DAYS: int = 2520  # 10 trading years
DEFAULT_RISK_FREE_RATE: Decimal = Decimal("0.02")  # 2%
DEFAULT_COMMISSION_RATE: Decimal = Decimal("0.001")  # 0.1%
DEFAULT_SLIPPAGE_RATE: Decimal = Decimal("0.0005")  # 0.05%
MAX_POSITION_SIZE_PCT: Decimal = Decimal("0.20")  # 20%
MAX_PORTFOLIO_LEVERAGE: Decimal = Decimal("2.0")  # 2x

# --- Optimization Defaults ---

DEFAULT_LOOKBACK_WINDOW: int = 252
DEFAULT_REBALANCE_FREQUENCY: str = "monthly"
DEFAULT_OPTIMIZATION_METHOD: str = "mean_variance"
DEFAULT_RISK_MODEL: str = "sample_covariance"
DEFAULT_COST_MODEL: str = "linear"
MAX_ITERATIONS_OPTIMIZATION: int = 10000
DEFAULT_TOLERANCE: Decimal = Decimal("1e-8")

# --- Risk Management ---

CONFIDENCE_LEVEL_95: Decimal = Decimal("0.95")
CONFIDENCE_LEVEL_99: Decimal = Decimal("0.99")
VAR_CONFIDENCE_LEVEL: Decimal = Decimal("0.95")
ES_CONFIDENCE_LEVEL: Decimal = Decimal("0.975")
MAX_DRAWDOWN_LIMIT: Decimal = Decimal("0.20")  # 20%
MAX_DAILY_LOSS_LIMIT: Decimal = Decimal("0.05")  # 5%
MAX_POSITION_CONCENTRATION: Decimal = Decimal("0.10")  # 10%

# --- Statistical ---

DEFAULT_CORRELATION_WINDOW: int = 252
MIN_OBSERVATIONS: int = 30
MAX_CORRELATION: Decimal = Decimal("1.0")
MIN_CORRELATION: Decimal = Decimal("-1.0")

# --- Technical Indicator Defaults ---

DEFAULT_VOLATILITY_WINDOW: int = 20
DEFAULT_MOMENTUM_WINDOW: int = 20
DEFAULT_MEAN_REVERSION_WINDOW: int = 20
DEFAULT_VOLUME_WINDOW: int = 20
DEFAULT_RSI_PERIOD: int = 14
DEFAULT_MACD_FAST: int = 12
DEFAULT_MACD_SLOW: int = 26
DEFAULT_MACD_SIGNAL: int = 9
DEFAULT_BOLLINGER_PERIOD: int = 20
DEFAULT_BOLLINGER_STD: Decimal = Decimal("2.0")
DEFAULT_ATR_PERIOD: int = 14
DEFAULT_STOCHASTIC_K: int = 14
DEFAULT_STOCHASTIC_D: int = 3
DEFAULT_WILLIAMS_R_PERIOD: int = 14
DEFAULT_CCI_PERIOD: int = 20
DEFAULT_ADX_PERIOD: int = 14
DEFAULT_OBV_PERIOD: int = 20
DEFAULT_VWAP_PERIOD: int = 1
DEFAULT_TWAP_PERIOD: int = 1

# --- Data Quality ---

MAX_MISSING_DATA_PCT: Decimal = Decimal("0.05")  # 5%
MAX_OUTLIER_ZSCORE: Decimal = Decimal("5.0")
MIN_LIQUIDITY_VOLUME: Decimal = Decimal("100000")  # $100k daily volume
MAX_SPREAD_BPS: int = 100  # 100 basis points = 1%

# --- API & Rate Limits ---

DEFAULT_REQUEST_TIMEOUT: int = 30  # seconds
DEFAULT_MAX_RETRIES: int = 3
DEFAULT_RETRY_BACKOFF: float = 1.0  # seconds
DEFAULT_RATE_LIMIT_PER_SECOND: int = 10
DEFAULT_RATE_LIMIT_PER_MINUTE: int = 100
DEFAULT_RATE_LIMIT_PER_HOUR: int = 1000
DEFAULT_BATCH_SIZE: int = 100
MAX_BATCH_SIZE: int = 1000

# --- Cache ---

DEFAULT_CACHE_TTL_SECONDS: int = 300  # 5 minutes
MARKET_DATA_CACHE_TTL: int = 60  # 1 minute
REFERENCE_DATA_CACHE_TTL: int = 86400  # 24 hours
FUNDAMENTAL_DATA_CACHE_TTL: int = 86400 * 7  # 7 days

# --- Database ---

DEFAULT_POOL_SIZE: int = 20
DEFAULT_MAX_OVERFLOW: int = 10
DEFAULT_POOL_TIMEOUT: int = 30
DEFAULT_POOL_RECYCLE: int = 3600
DEFAULT_ECHO_SQL: bool = False

# --- Message Queue ---

DEFAULT_KAFKA_BOOTSTRAP_SERVERS: str = "localhost:9092"
DEFAULT_KAFKA_CONSUMER_GROUP: str = "alphaquant"
DEFAULT_KAFKA_AUTO_OFFSET_RESET: str = "latest"
DEFAULT_KAFKA_ENABLE_AUTO_COMMIT: bool = True

# --- Monitoring ---

DEFAULT_METRICS_PORT: int = 9090
DEFAULT_HEALTH_CHECK_INTERVAL: int = 30  # seconds
DEFAULT_LOG_LEVEL: str = "INFO"
DEFAULT_LOG_FORMAT: str = "json"

# --- Feature Flags ---

ENABLE_BACKTESTING: bool = True
ENABLE_LIVE_TRADING: bool = False
ENABLE_PAPER_TRADING: bool = True
ENABLE_ML_TRAINING: bool = True
ENABLE_OPTIMIZATION: bool = True
ENABLE_RISK_MANAGEMENT: bool = True
ENABLE_ALTERNATIVE_DATA: bool = False

# --- Version ---

__version__: str = "0.1.0"
__api_version__: str = "v1"
__schema_version__: str = "1.0.0"

# --- Pendulum Timezone Objects ---

UTC = pendulum.timezone(TIMEZONE_UTC)
NY = pendulum.timezone(TIMEZONE_NY)
LONDON = pendulum.timezone(TIMEZONE_LONDON)
TOKYO = pendulum.timezone(TIMEZONE_TOKYO)
HONG_KONG = pendulum.timezone(TIMEZONE_HONG_KONG)
SYDNEY = pendulum.timezone(TIMEZONE_SYDNEY)

# --- Trading Calendar ---

US_HOLIDAYS_2024 = [
    "2024-01-01",  # New Year's Day
    "2024-01-15",  # Martin Luther King Jr. Day
    "2024-02-19",  # Presidents Day
    "2024-03-29",  # Good Friday
    "2024-05-27",  # Memorial Day
    "2024-06-19",  # Juneteenth
    "2024-07-04",  # Independence Day
    "2024-09-02",  # Labor Day
    "2024-11-28",  # Thanksgiving
    "2024-12-25",  # Christmas Day
]

US_HOLIDAYS_2025 = [
    "2025-01-01",  # New Year's Day
    "2025-01-20",  # Martin Luther King Jr. Day
    "2025-02-17",  # Presidents Day
    "2025-04-18",  # Good Friday
    "2025-05-26",  # Memorial Day
    "2025-06-19",  # Juneteenth
    "2025-07-04",  # Independence Day
    "2025-09-01",  # Labor Day
    "2025-11-27",  # Thanksgiving
    "2025-12-25",  # Christmas Day
]

__all__ = [
    # Precision
    "DECIMAL_PRECISION",
    "PRICE_PRECISION",
    "QUANTITY_PRECISION",
    "PERCENTAGE_PRECISION",
    "BASIS_POINT_PRECISION",
    # Defaults
    "DEFAULT_CURRENCY",
    "DEFAULT_EXCHANGE",
    "MAX_SYMBOL_LENGTH",
    # Price/Quantity
    "MIN_PRICE",
    "MAX_PRICE",
    "MIN_QUANTITY",
    "MAX_QUANTITY",
    # Trading Hours
    "TRADING_HOURS_START",
    "TRADING_HOURS_END",
    "PRE_MARKET_START",
    "AFTER_HOURS_END",
    # Timezones
    "TIMEZONE_UTC",
    "TIMEZONE_NY",
    "TIMEZONE_LONDON",
    "TIMEZONE_TOKYO",
    "TIMEZONE_HONG_KONG",
    "TIMEZONE_SYDNEY",
    # Parameters
    "DEFAULT_LOOKBACK_DAYS",
    "MAX_LOOKBACK_DAYS",
    "DEFAULT_RISK_FREE_RATE",
    "DEFAULT_COMMISSION_RATE",
    "DEFAULT_SLIPPAGE_RATE",
    "MAX_POSITION_SIZE_PCT",
    "MAX_PORTFOLIO_LEVERAGE",
    # Optimization
    "DEFAULT_LOOKBACK_WINDOW",
    "DEFAULT_REBALANCE_FREQUENCY",
    "DEFAULT_OPTIMIZATION_METHOD",
    "DEFAULT_RISK_MODEL",
    "DEFAULT_COST_MODEL",
    "MAX_ITERATIONS_OPTIMIZATION",
    "DEFAULT_TOLERANCE",
    # Risk
    "CONFIDENCE_LEVEL_95",
    "CONFIDENCE_LEVEL_99",
    "VAR_CONFIDENCE_LEVEL",
    "ES_CONFIDENCE_LEVEL",
    "MAX_DRAWDOWN_LIMIT",
    "MAX_DAILY_LOSS_LIMIT",
    "MAX_POSITION_CONCENTRATION",
    # Statistical
    "DEFAULT_CORRELATION_WINDOW",
    "MIN_OBSERVATIONS",
    "MAX_CORRELATION",
    "MIN_CORRELATION",
    # Technical
    "DEFAULT_VOLATILITY_WINDOW",
    "DEFAULT_MOMENTUM_WINDOW",
    "DEFAULT_MEAN_REVERSION_WINDOW",
    "DEFAULT_VOLUME_WINDOW",
    "DEFAULT_RSI_PERIOD",
    "DEFAULT_MACD_FAST",
    "DEFAULT_MACD_SLOW",
    "DEFAULT_MACD_SIGNAL",
    "DEFAULT_BOLLINGER_PERIOD",
    "DEFAULT_BOLLINGER_STD",
    "DEFAULT_ATR_PERIOD",
    "DEFAULT_STOCHASTIC_K",
    "DEFAULT_STOCHASTIC_D",
    "DEFAULT_WILLIAMS_R_PERIOD",
    "DEFAULT_CCI_PERIOD",
    "DEFAULT_ADX_PERIOD",
    "DEFAULT_OBV_PERIOD",
    "DEFAULT_VWAP_PERIOD",
    "DEFAULT_TWAP_PERIOD",
    # Data Quality
    "MAX_MISSING_DATA_PCT",
    "MAX_OUTLIER_ZSCORE",
    "MIN_LIQUIDITY_VOLUME",
    "MAX_SPREAD_BPS",
    # API
    "DEFAULT_REQUEST_TIMEOUT",
    "DEFAULT_MAX_RETRIES",
    "DEFAULT_RETRY_BACKOFF",
    "DEFAULT_RATE_LIMIT_PER_SECOND",
    "DEFAULT_RATE_LIMIT_PER_MINUTE",
    "DEFAULT_RATE_LIMIT_PER_HOUR",
    "DEFAULT_BATCH_SIZE",
    "MAX_BATCH_SIZE",
    # Cache
    "DEFAULT_CACHE_TTL_SECONDS",
    "MARKET_DATA_CACHE_TTL",
    "REFERENCE_DATA_CACHE_TTL",
    "FUNDAMENTAL_DATA_CACHE_TTL",
    # Database
    "DEFAULT_POOL_SIZE",
    "DEFAULT_MAX_OVERFLOW",
    "DEFAULT_POOL_TIMEOUT",
    "DEFAULT_POOL_RECYCLE",
    "DEFAULT_ECHO_SQL",
    # Kafka
    "DEFAULT_KAFKA_BOOTSTRAP_SERVERS",
    "DEFAULT_KAFKA_CONSUMER_GROUP",
    "DEFAULT_KAFKA_AUTO_OFFSET_RESET",
    "DEFAULT_KAFKA_ENABLE_AUTO_COMMIT",
    # Monitoring
    "DEFAULT_METRICS_PORT",
    "DEFAULT_HEALTH_CHECK_INTERVAL",
    "DEFAULT_LOG_LEVEL",
    "DEFAULT_LOG_FORMAT",
    # Feature Flags
    "ENABLE_BACKTESTING",
    "ENABLE_LIVE_TRADING",
    "ENABLE_PAPER_TRADING",
    "ENABLE_ML_TRAINING",
    "ENABLE_OPTIMIZATION",
    "ENABLE_RISK_MANAGEMENT",
    "ENABLE_ALTERNATIVE_DATA",
    # Version
    "__version__",
    "__api_version__",
    "__schema_version__",
    # Timezones
    "UTC",
    "NY",
    "LONDON",
    "TOKYO",
    "HONG_KONG",
    "SYDNEY",
    # Holidays
    "US_HOLIDAYS_2024",
    "US_HOLIDAYS_2025",
]