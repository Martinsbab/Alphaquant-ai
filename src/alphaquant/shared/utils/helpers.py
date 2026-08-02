"""
AlphaQuant AI - General Helper Utilities

Collection, math, financial return calculations, and pandas/numpy manipulation helpers.
"""

from __future__ import annotations

from decimal import Decimal, ROUND_HALF_UP
from typing import Any, Dict, List, Sequence, Tuple, TypeVar
import numpy as np
import pandas as pd

from alphaquant.shared.utils.constants import (
    PRICE_PRECISION,
    QUANTITY_PRECISION,
)

T = TypeVar("T")


# --- Rounding & Decimal Math ---

def round_price(value: Decimal | float | int) -> Decimal:
    """
    Round numeric value to system price precision.

    Args:
        value: Numeric input.

    Returns:
        Quantized Decimal.
    """
    d = Decimal(str(value))
    return d.quantize(Decimal(f"1.{'0' * PRICE_PRECISION}"), rounding=ROUND_HALF_UP)


def round_quantity(value: Decimal | float | int) -> Decimal:
    """
    Round numeric value to system quantity precision.

    Args:
        value: Numeric input.

    Returns:
        Quantized Decimal.
    """
    d = Decimal(str(value))
    return d.quantize(Decimal(f"1.{'0' * QUANTITY_PRECISION}"), rounding=ROUND_HALF_UP)


def round_decimal(value: Decimal | float | int, precision: int) -> Decimal:
    """
    Round numeric value to specific decimal precision.

    Args:
        value: Numeric input.
        precision: Number of decimal places.

    Returns:
        Quantized Decimal.
    """
    d = Decimal(str(value))
    fmt = "0" if precision == 0 else f"1.{'0' * precision}"
    return d.quantize(Decimal(fmt), rounding=ROUND_HALF_UP)


def clamp(value: Decimal | float | int, min_val: Decimal | float | int, max_val: Decimal | float | int) -> Decimal:
    """
    Clamp a value within [min_val, max_val] boundaries.

    Args:
        value: Value to clamp.
        min_val: Minimum limit.
        max_val: Maximum limit.

    Returns:
        Clamped Decimal value.
    """
    v = Decimal(str(value))
    mn = Decimal(str(min_val))
    mx = Decimal(str(max_val))
    return max(mn, min(v, mx))


def safe_divide(
    numerator: Decimal | float | int,
    denominator: Decimal | float | int,
    default: Decimal | float | int = 0,
) -> Decimal:
    """
    Perform division safely, returning default if denominator is zero.

    Args:
        numerator: Dividend.
        denominator: Divisor.
        default: Fallback return value if denominator is 0.

    Returns:
        Resulting Decimal quotient.
    """
    num = Decimal(str(numerator))
    den = Decimal(str(denominator))
    if den == Decimal("0"):
        return Decimal(str(default))
    return num / den


def percentage_change(old_val: Decimal | float | int, new_val: Decimal | float | int) -> Decimal:
    """
    Calculate percentage change between two values: (new - old) / old.

    Args:
        old_val: Initial value.
        new_val: Target value.

    Returns:
        Percentage change as Decimal fraction.
    """
    old_d = Decimal(str(old_val))
    new_d = Decimal(str(new_val))
    if old_d == Decimal("0"):
        return Decimal("0")
    return (new_d - old_d) / old_d


def bps_to_decimal(bps: Decimal | float | int) -> Decimal:
    """Convert basis points to decimal fraction (100 bps = 0.01)."""
    return Decimal(str(bps)) / Decimal("10000")


def decimal_to_bps(val: Decimal | float | int) -> Decimal:
    """Convert decimal fraction to basis points (0.01 = 100 bps)."""
    return Decimal(str(val)) * Decimal("10000")


# --- Financial Returns & Analytics ---

def log_return(prices: pd.Series | Sequence, periods: int = 1) -> pd.Series:
    """Calculate log returns for a price series: log(p_t / p_{t-k})."""
    if not isinstance(prices, pd.Series):
        prices = pd.Series(prices)
    return np.log(prices / prices.shift(periods))


def simple_return(prices: pd.Series | Sequence, periods: int = 1) -> pd.Series:
    """Calculate percentage returns for a price series: (p_t - p_{t-k}) / p_{t-k}."""
    if not isinstance(prices, pd.Series):
        prices = pd.Series(prices)
    return prices.pct_change(periods)


def annualize_return(returns: pd.Series | Sequence, periods_per_year: int = 252) -> float:
    """Calculate annualized mean return."""
    if not isinstance(returns, pd.Series):
        returns = pd.Series(returns)
    return float(returns.mean() * periods_per_year)


def annualize_volatility(returns: pd.Series | Sequence, periods_per_year: int = 252) -> float:
    """Calculate annualized return volatility."""
    if not isinstance(returns, pd.Series):
        returns = pd.Series(returns)
    return float(returns.std() * np.sqrt(periods_per_year))


def sharpe_ratio(
    returns: pd.Series | Sequence, risk_free: float = 0.02, periods_per_year: int = 252
) -> float:
    """Calculate annualized Sharpe Ratio."""
    if not isinstance(returns, pd.Series):
        returns = pd.Series(returns)
    excess = returns - (risk_free / periods_per_year)
    std = excess.std()
    if std == 0 or np.isnan(std):
        return 0.0
    return float((excess.mean() / std) * np.sqrt(periods_per_year))


def sortino_ratio(
    returns: pd.Series | Sequence, risk_free: float = 0.02, periods_per_year: int = 252
) -> float:
    """Calculate annualized Sortino Ratio (downside risk deviation)."""
    if not isinstance(returns, pd.Series):
        returns = pd.Series(returns)
    excess = returns - (risk_free / periods_per_year)
    downside = excess[excess < 0]
    std = downside.std()
    if std == 0 or np.isnan(std) or len(downside) == 0:
        return 0.0
    return float((excess.mean() / std) * np.sqrt(periods_per_year))


def max_drawdown(returns: pd.Series | Sequence) -> Tuple[float, Any, Any]:
    """
    Calculate maximum drawdown magnitude and start/end peak dates.

    Args:
        returns: Series of daily/periodic returns.

    Returns:
        Tuple: (max_drawdown float, start_peak_index, end_trough_index).
    """
    if not isinstance(returns, pd.Series):
        returns = pd.Series(returns)

    cum_returns = (1 + returns).cumprod()
    running_max = cum_returns.cummax()
    drawdown = (cum_returns - running_max) / running_max

    min_dd = float(drawdown.min())
    if np.isnan(min_dd):
        return 0.0, None, None

    end_idx = drawdown.idxmin()
    start_idx = cum_returns.loc[:end_idx].idxmax()

    return min_dd, start_idx, end_idx


# --- Collections & Structures ---

def chunked(seq: Sequence[T], size: int) -> List[List[T]]:
    """Split a sequence into uniform chunks of maximum specified size."""
    if size <= 0:
        raise ValueError("Chunk size must be positive")
    return [list(seq[i : i + size]) for i in range(0, len(seq), size)]


def flatten(nested: Sequence[Sequence[T]]) -> List[T]:
    """Flatten a list of nested sequences into a single list."""
    return [item for sublist in nested for item in sublist]


def unique_preserve_order(seq: Sequence[T]) -> List[T]:
    """Remove duplicates from a sequence while maintaining original order."""
    seen = set()
    return [x for x in seq if not (x in seen or seen.add(x))]


def deep_update(target: Dict[str, Any], source: Dict[str, Any]) -> Dict[str, Any]:
    """Recursively update a nested dictionary with key-value pairs from source."""
    for key, value in source.items():
        if isinstance(value, dict) and key in target and isinstance(target[key], dict):
            deep_update(target[key], value)
        else:
            target[key] = value
    return target


# --- Pandas / NumPy Utilities ---

def ensure_datetime_index(df_or_series: pd.DataFrame | pd.Series) -> pd.DatetimeIndex:
    """Ensure DataFrame or Series index is converted to DatetimeIndex."""
    if isinstance(df_or_series.index, pd.DatetimeIndex):
        return df_or_series.index
    return pd.DatetimeIndex(df_or_series.index)


def align_series(*series_list: pd.Series, method: str = "ffill") -> List[pd.Series]:
    """Align multiple pandas Series onto a shared union DatetimeIndex."""
    if not series_list:
        return []

    combined_idx = series_list[0].index
    for s in series_list[1:]:
        combined_idx = combined_idx.union(s.index)

    return [s.reindex(combined_idx).ffill() for s in series_list]


__all__ = [
    "round_price",
    "round_quantity",
    "round_decimal",
    "clamp",
    "safe_divide",
    "percentage_change",
    "bps_to_decimal",
    "decimal_to_bps",
    "log_return",
    "simple_return",
    "annualize_return",
    "annualize_volatility",
    "sharpe_ratio",
    "sortino_ratio",
    "max_drawdown",
    "chunked",
    "flatten",
    "unique_preserve_order",
    "deep_update",
    "ensure_datetime_index",
    "align_series",
]
