"""
AlphaQuant AI - Utility Constants

Central constants for timezones, numerical precisions, financial thresholds,
and indicator defaults used across utilities.
"""

from __future__ import annotations

from decimal import Decimal

# --- Timezones ---
TIMEZONE_UTC: str = "UTC"
TIMEZONE_NY: str = "America/New_York"
TIMEZONE_LONDON: str = "Europe/London"
TIMEZONE_TOKYO: str = "Asia/Tokyo"

# --- Trading Hours (US Market) ---
TRADING_HOURS_START: str = "09:30:00"
TRADING_HOURS_END: str = "16:00:00"

# --- Precisions ---
DECIMAL_PRECISION: int = 28
PRICE_PRECISION: int = 8
QUANTITY_PRECISION: int = 8
PERCENTAGE_PRECISION: int = 4
BASIS_POINT_PRECISION: int = 2

# --- Boundary Limits ---
MIN_PRICE: Decimal = Decimal("0.000001")
MAX_PRICE: Decimal = Decimal("1000000.0")
MIN_QUANTITY: Decimal = Decimal("0.000001")
MAX_QUANTITY: Decimal = Decimal("1000000000.0")

# --- Defaults ---
DEFAULT_CURRENCY: str = "USD"
DEFAULT_EXCHANGE: str = "NASDAQ"
MAX_SYMBOL_LENGTH: int = 20

# --- Financial & Risk Thresholds ---
DEFAULT_RISK_FREE_RATE: float = 0.02
DEFAULT_COMMISSION_RATE: Decimal = Decimal("0.0005")
DEFAULT_SLIPPAGE_RATE: Decimal = Decimal("0.0001")
MAX_POSITION_SIZE_PCT: float = 0.25
MAX_PORTFOLIO_LEVERAGE: float = 2.0
CONFIDENCE_LEVEL_95: float = 0.95
CONFIDENCE_LEVEL_99: float = 0.99

# --- Technical Indicator Defaults ---
DEFAULT_RSI_PERIOD: int = 14
DEFAULT_MACD_FAST: int = 12
DEFAULT_MACD_SLOW: int = 26
DEFAULT_MACD_SIGNAL: int = 9
DEFAULT_BOLLINGER_PERIOD: int = 20
DEFAULT_BOLLINGER_STD: float = 2.0
DEFAULT_ATR_PERIOD: int = 14

__all__ = [
    "TIMEZONE_UTC",
    "TIMEZONE_NY",
    "TIMEZONE_LONDON",
    "TIMEZONE_TOKYO",
    "TRADING_HOURS_START",
    "TRADING_HOURS_END",
    "DECIMAL_PRECISION",
    "PRICE_PRECISION",
    "QUANTITY_PRECISION",
    "PERCENTAGE_PRECISION",
    "BASIS_POINT_PRECISION",
    "MIN_PRICE",
    "MAX_PRICE",
    "MIN_QUANTITY",
    "MAX_QUANTITY",
    "DEFAULT_CURRENCY",
    "DEFAULT_EXCHANGE",
    "MAX_SYMBOL_LENGTH",
    "DEFAULT_RISK_FREE_RATE",
    "DEFAULT_COMMISSION_RATE",
    "DEFAULT_SLIPPAGE_RATE",
    "MAX_POSITION_SIZE_PCT",
    "MAX_PORTFOLIO_LEVERAGE",
    "CONFIDENCE_LEVEL_95",
    "CONFIDENCE_LEVEL_99",
    "DEFAULT_RSI_PERIOD",
    "DEFAULT_MACD_FAST",
    "DEFAULT_MACD_SLOW",
    "DEFAULT_MACD_SIGNAL",
    "DEFAULT_BOLLINGER_PERIOD",
    "DEFAULT_BOLLINGER_STD",
    "DEFAULT_ATR_PERIOD",
]
