"""
AlphaQuant AI - Shared Kernel Utilities

Utility functions for date/time, validation, and common operations.
"""

from __future__ import annotations

from datetime import datetime, date, timedelta
from decimal import Decimal, ROUND_HALF_UP
from typing import TypeVar, Generic, Sequence, overload
import uuid
import pendulum
import numpy as np
import pandas as pd
from pathlib import Path

from alphaquant.shared.kernel.constants import (
    UTC,
    NY,
    LONDON,
    TOKYO,
    PRICE_PRECISION,
    QUANTITY_PRECISION,
    PERCENTAGE_PRECISION,
    BASIS_POINT_PRECISION,
    MIN_PRICE,
    MAX_PRICE,
    MIN_QUANTITY,
    MAX_QUANTITY,
    MAX_POSITION_SIZE_PCT,
    MAX_PORTFOLIO_LEVERAGE,
)

T = TypeVar("T")


# --- ID Generation ---

def generate_id() -> uuid.UUID:
    """Generate a new UUID."""
    return uuid.uuid4()


def generate_correlation_id() -> str:
    """Generate a correlation ID for request tracing."""
    return str(uuid.uuid4())


# --- Date/Time Utilities ---

def now_utc() -> datetime:
    """Get current UTC datetime with timezone info."""
    return pendulum.now(UTC)


def now_ny() -> datetime:
    """Get current New York datetime with timezone info."""
    return pendulum.now(NY)


def now_london() -> datetime:
    """Get current London datetime with timezone info."""
    return pendulum.now(LONDON)


def now_tokyo() -> datetime:
    """Get current Tokyo datetime with timezone info."""
    return pendulum.now(TOKYO)


def today_utc() -> date:
    """Get current UTC date."""
    return now_utc().date()


def today_ny() -> date:
    """Get current New York date."""
    return now_ny().date()


def parse_datetime(value: str | datetime | date, tz: str = "UTC") -> datetime:
    """Parse datetime from string, datetime, or date."""
    if isinstance(value, datetime):
        return value if value.tzinfo else value.replace(tzinfo=UTC)
    if isinstance(value, date):
        return pendulum.datetime(value.year, value.month, value.day, tz=tz)
    return pendulum.parse(value, tz=tz)


def parse_date(value: str | datetime | date) -> date:
    """Parse date from string, datetime, or date."""
    if isinstance(value, date):
        return value
    if isinstance(value, datetime):
        return value.date()
    return pendulum.parse(value).date()


def to_utc(dt: datetime) -> datetime:
    """Convert datetime to UTC."""
    if dt.tzinfo is None:
        return dt.replace(tzinfo=UTC)
    return dt.in_timezone(UTC)


def to_timezone(dt: datetime, tz: str) -> datetime:
    """Convert datetime to specified timezone."""
    if dt.tzinfo is None:
        return dt.replace(tzinfo=pendulum.timezone(tz))
    return dt.in_timezone(pendulum.timezone(tz))


def start_of_day(dt: datetime | date, tz: str = "UTC") -> datetime:
    """Get start of day (00:00:00) for given date/datetime."""
    if isinstance(dt, date) and not isinstance(dt, datetime):
        return pendulum.datetime(dt.year, dt.month, dt.day, tz=tz)
    return pendulum.instance(dt).start_of("day")


def end_of_day(dt: datetime | date, tz: str = "UTC") -> datetime:
    """Get end of day (23:59:59.999999) for given date/datetime."""
    if isinstance(dt, date) and not isinstance(dt, datetime):
        return pendulum.datetime(dt.year, dt.month, dt.day, 23, 59, 59, 999999, tz=tz)
    return pendulum.instance(dt).end_of("day")


def is_market_hours(dt: datetime | date | None = None, tz: str = "US/Eastern") -> bool:
    """Check if datetime is within market hours (9:30-16:00 ET)."""
    if dt is None:
        dt = now_utc()
    if isinstance(dt, date) and not isinstance(dt, datetime):
        return False
    et_dt = to_timezone(dt, tz)
    if et_dt.weekday() >= 5:  # Weekend
        return False
    market_open = et_dt.replace(hour=9, minute=30, second=0, microsecond=0)
    market_close = et_dt.replace(hour=16, minute=0, second=0, microsecond=0)
    return market_open <= et_dt <= market_close


def is_trading_day(dt: datetime | date, holidays: Sequence[date] | None = None) -> bool:
    """Check if date is a trading day (weekday and not a holiday)."""
    d = dt if isinstance(dt, date) else dt.date()
    if d.weekday() >= 5:  # Saturday = 5, Sunday = 6
        return False
    if holidays and d in holidays:
        return False
    return True


def next_trading_day(dt: datetime | date, holidays: Sequence[date] | None = None) -> date:
    """Get next trading day."""
    d = dt if isinstance(dt, date) else dt.date()
    while True:
        d += timedelta(days=1)
        if is_trading_day(d, holidays):
            return d


def previous_trading_day(dt: datetime | date, holidays: Sequence[date] | None = None) -> date:
    """Get previous trading day."""
    d = dt if isinstance(dt, date) else dt.date()
    while True:
        d -= timedelta(days=1)
        if is_trading_day(d, holidays):
            return d


def trading_days_between(
    start: datetime | date,
    end: datetime | date,
    holidays: Sequence[date] | None = None,
) -> int:
    """Count trading days between two dates (inclusive)."""
    start_d = start if isinstance(start, date) else start.date()
    end_d = end if isinstance(end, date) else end.date()
    count = 0
    current = start_d
    while current <= end_d:
        if is_trading_day(current, holidays):
            count += 1
        current += timedelta(days=1)
    return count


def align_to_trading_calendar(
    dates: Sequence[datetime | date],
    holidays: Sequence[date] | None = None,
) -> list[date]:
    """Align dates to trading calendar (forward fill for non-trading days)."""
    aligned = []
    for d in dates:
        date_obj = d if isinstance(d, date) else d.date()
        if is_trading_day(date_obj, holidays):
            aligned.append(date_obj)
        else:
            aligned.append(next_trading_day(date_obj, holidays))
    return aligned


# --- Decimal/Number Utilities ---

def round_price(value: Decimal | float | int) -> Decimal:
    """Round value to price precision."""
    d = Decimal(str(value))
    return d.quantize(Decimal(f"1.{'0' * PRICE_PRECISION}"), rounding=ROUND_HALF_UP)


def round_quantity(value: Decimal | float | int) -> Decimal:
    """Round value to quantity precision."""
    d = Decimal(str(value))
    return d.quantize(Decimal(f"1.{'0' * QUANTITY_PRECISION}"), rounding=ROUND_HALF_UP)


def round_decimal(value: Decimal | float | int, precision: int) -> Decimal:
    """Round value to specified decimal precision."""
    d = Decimal(str(value))
    return d.quantize(Decimal(f"1.{'0' * precision}"), rounding=ROUND_HALF_UP)


def round_percentage(value: Decimal | float | int) -> Decimal:
    """Round value to percentage precision."""
    d = Decimal(str(value))
    return d.quantize(Decimal(f"1.{'0' * PERCENTAGE_PRECISION}"), rounding=ROUND_HALF_UP)


def round_basis_points(value: Decimal | float | int) -> Decimal:
    """Round value to basis point precision."""
    d = Decimal(str(value))
    return d.quantize(Decimal(f"1.{'0' * BASIS_POINT_PRECISION}"), rounding=ROUND_HALF_UP)


def to_decimal(value: Decimal | float | int | str) -> Decimal:
    """Convert value to Decimal."""
    if isinstance(value, Decimal):
        return value
    return Decimal(str(value))


def clamp(value: Decimal | float | int, min_val: Decimal | float | int, max_val: Decimal | float | int) -> Decimal:
    """Clamp value between min and max."""
    v = to_decimal(value)
    min_d = to_decimal(min_val)
    max_d = to_decimal(max_val)
    return max(min_d, min(v, max_d))


def safe_divide(
    numerator: Decimal | float | int,
    denominator: Decimal | float | int,
    default: Decimal | float | int = 0,
) -> Decimal:
    """Safely divide, returning default if denominator is zero."""
    num = to_decimal(numerator)
    den = to_decimal(denominator)
    if den == 0:
        return to_decimal(default)
    return num / den


def bps_to_decimal(bps: Decimal | float | int) -> Decimal:
    """Convert basis points to decimal (1 bp = 0.0001)."""
    return to_decimal(bps) / Decimal("10000")


def decimal_to_bps(value: Decimal | float | int) -> Decimal:
    """Convert decimal to basis points."""
    return to_decimal(value) * Decimal("10000")


def pct_to_decimal(pct: Decimal | float | int) -> Decimal:
    """Convert percentage to decimal (1% = 0.01)."""
    return to_decimal(pct) / Decimal("100")


def decimal_to_pct(value: Decimal | float | int) -> Decimal:
    """Convert decimal to percentage."""
    return to_decimal(value) * Decimal("100")


def percentage_change(old: Decimal | float | int, new: Decimal | float | int) -> Decimal:
    """Calculate percentage change from old to new."""
    old_d = to_decimal(old)
    new_d = to_decimal(new)
    if old_d == 0:
        return Decimal("0")
    return (new_d - old_d) / old_d


# --- Return Calculations ---

def log_return(prices: pd.Series | Sequence, periods: int = 1) -> pd.Series:
    """Calculate log returns from price series."""
    if not isinstance(prices, pd.Series):
        prices = pd.Series(prices)
    return np.log(prices / prices.shift(periods))


def simple_return(prices: pd.Series | Sequence, periods: int = 1) -> pd.Series:
    """Calculate simple returns from price series."""
    if not isinstance(prices, pd.Series):
        prices = pd.Series(prices)
    return prices.pct_change(periods)


def annualize_return(returns: pd.Series | Sequence, periods_per_year: int = 252) -> float:
    """Annualize return series."""
    if not isinstance(returns, pd.Series):
        returns = pd.Series(returns)
    return float(returns.mean() * periods_per_year)


def annualize_volatility(returns: pd.Series | Sequence, periods_per_year: int = 252) -> float:
    """Annualize volatility from return series."""
    if not isinstance(returns, pd.Series):
        returns = pd.Series(returns)
    return float(returns.std() * np.sqrt(periods_per_year))


def sharpe_ratio(
    returns: pd.Series | Sequence,
    risk_free: float = 0.02,
    periods_per_year: int = 252,
) -> float:
    """Calculate annualized Sharpe ratio."""
    if not isinstance(returns, pd.Series):
        returns = pd.Series(returns)
    excess_returns = returns - risk_free / periods_per_year
    if excess_returns.std() == 0:
        return 0.0
    return float(excess_returns.mean() / excess_returns.std() * np.sqrt(periods_per_year))


def sortino_ratio(
    returns: pd.Series | Sequence,
    risk_free: float = 0.02,
    periods_per_year: int = 252,
) -> float:
    """Calculate annualized Sortino ratio."""
    if not isinstance(returns, pd.Series):
        returns = pd.Series(returns)
    excess_returns = returns - risk_free / periods_per_year
    downside_returns = excess_returns[excess_returns < 0]
    if len(downside_returns) == 0 or downside_returns.std() == 0:
        return 0.0
    return float(excess_returns.mean() / downside_returns.std() * np.sqrt(periods_per_year))


def calmar_ratio(returns: pd.Series | Sequence, periods_per_year: int = 252) -> float:
    """Calculate Calmar ratio (annualized return / max drawdown)."""
    if not isinstance(returns, pd.Series):
        returns = pd.Series(returns)
    max_dd, _, _ = max_drawdown(returns)
    if max_dd == 0:
        return float("inf")
    annual_return = returns.mean() * periods_per_year
    return float(annual_return / abs(max_dd))


def max_drawdown(returns: pd.Series | Sequence) -> tuple[float, pd.Timestamp, pd.Timestamp]:
    """Calculate maximum drawdown and its start/end dates."""
    if not isinstance(returns, pd.Series):
        returns = pd.Series(returns)
    cumulative = (1 + returns).cumprod()
    running_max = cumulative.expanding().max()
    drawdown = (cumulative - running_max) / running_max
    max_dd = float(drawdown.min())
    end_date = drawdown.idxmin()
    start_date = cumulative[:end_date].idxmax()
    return max_dd, start_date, end_date


# --- Risk Metrics ---

def var_historical(returns: pd.Series | Sequence, confidence: float = 0.95) -> float:
    """Calculate historical Value at Risk."""
    if not isinstance(returns, pd.Series):
        returns = pd.Series(returns)
    return float(np.percentile(returns.dropna(), (1 - confidence) * 100))


def var_parametric(returns: pd.Series | Sequence, confidence: float = 0.95) -> float:
    """Calculate parametric Value at Risk."""
    if not isinstance(returns, pd.Series):
        returns = pd.Series(returns)
    from scipy import stats
    mean = returns.mean()
    std = returns.std()
    z = stats.norm.ppf(1 - confidence)
    return float(mean + z * std)


def expected_shortfall(returns: pd.Series | Sequence, confidence: float = 0.95) -> float:
    """Calculate Expected Shortfall (Conditional VaR)."""
    if not isinstance(returns, pd.Series):
        returns = pd.Series(returns)
    var = var_historical(returns, confidence)
    tail_returns = returns[returns <= var]
    if len(tail_returns) == 0:
        return float(var)
    return float(tail_returns.mean())


def correlation_matrix(returns: pd.DataFrame) -> pd.DataFrame:
    """Calculate correlation matrix from returns DataFrame."""
    return returns.corr()


def covariance_matrix(returns: pd.DataFrame, periods_per_year: int = 252) -> pd.DataFrame:
    """Calculate annualized covariance matrix from returns DataFrame."""
    return returns.cov() * periods_per_year


def portfolio_variance(weights: np.ndarray, cov_matrix: np.ndarray) -> float:
    """Calculate portfolio variance."""
    return float(weights @ cov_matrix @ weights)


def portfolio_volatility(weights: np.ndarray, cov_matrix: np.ndarray) -> float:
    """Calculate portfolio volatility."""
    return np.sqrt(portfolio_variance(weights, cov_matrix))


def portfolio_return(weights: np.ndarray, expected_returns: np.ndarray) -> float:
    """Calculate portfolio expected return."""
    return float(weights @ expected_returns)


# --- Portfolio Optimization Helpers ---

def efficient_frontier(
    expected_returns: np.ndarray,
    cov_matrix: np.ndarray,
    n_portfolios: int = 100,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Generate efficient frontier portfolios.

    Returns:
        (weights, returns, volatilities) arrays
    """
    from scipy.optimize import minimize

    n_assets = len(expected_returns)
    target_returns = np.linspace(expected_returns.min(), expected_returns.max(), n_portfolios)

    weights_list = []
    returns_list = []
    vols_list = []

    for target_ret in target_returns:
        constraints = [
            {"type": "eq", "fun": lambda w: np.sum(w) - 1},
            {"type": "eq", "fun": lambda w: w @ expected_returns - target_ret},
        ]
        bounds = [(0, 1) for _ in range(n_assets)]

        result = minimize(
            lambda w: portfolio_variance(w, cov_matrix),
            x0=np.ones(n_assets) / n_assets,
            method="SLSQP",
            bounds=bounds,
            constraints=constraints,
        )

        if result.success:
            weights_list.append(result.x)
            returns_list.append(target_ret)
            vols_list.append(np.sqrt(result.fun))

    return np.array(weights_list), np.array(returns_list), np.array(vols_list)


def minimum_variance_portfolio(
    expected_returns: np.ndarray,
    cov_matrix: np.ndarray,
) -> np.ndarray:
    """Calculate minimum variance portfolio weights."""
    from scipy.optimize import minimize

    n_assets = len(expected_returns)
    constraints = [{"type": "eq", "fun": lambda w: np.sum(w) - 1}]
    bounds = [(0, 1) for _ in range(n_assets)]

    result = minimize(
        lambda w: portfolio_variance(w, cov_matrix),
        x0=np.ones(n_assets) / n_assets,
        method="SLSQP",
        bounds=bounds,
        constraints=constraints,
    )

    return result.x if result.success else np.ones(n_assets) / n_assets


def maximum_sharpe_portfolio(
    expected_returns: np.ndarray,
    cov_matrix: np.ndarray,
    risk_free: float = 0.02,
) -> np.ndarray:
    """Calculate maximum Sharpe ratio portfolio weights."""
    from scipy.optimize import minimize

    n_assets = len(expected_returns)
    constraints = [{"type": "eq", "fun": lambda w: np.sum(w) - 1}]
    bounds = [(0, 1) for _ in range(n_assets)]

    def neg_sharpe(w):
        ret = portfolio_return(w, expected_returns)
        vol = portfolio_volatility(w, cov_matrix)
        if vol == 0:
            return 1e10
        return -(ret - risk_free) / vol

    result = minimize(
        neg_sharpe,
        x0=np.ones(n_assets) / n_assets,
        method="SLSQP",
        bounds=bounds,
        constraints=constraints,
    )

    return result.x if result.success else np.ones(n_assets) / n_assets


def risk_parity_portfolio(cov_matrix: np.ndarray) -> np.ndarray:
    """Calculate risk parity portfolio weights."""
    from scipy.optimize import minimize

    n_assets = cov_matrix.shape[0]

    def risk_contribution(w):
        port_vol = portfolio_volatility(w, cov_matrix)
        if port_vol == 0:
            return np.ones(n_assets) * 1e10
        marginal_contrib = cov_matrix @ w / port_vol
        contrib = w * marginal_contrib
        target = port_vol / n_assets
        return np.sum((contrib - target) ** 2)

    constraints = [{"type": "eq", "fun": lambda w: np.sum(w) - 1}]
    bounds = [(0, 1) for _ in range(n_assets)]

    result = minimize(
        risk_contribution,
        x0=np.ones(n_assets) / n_assets,
        method="SLSQP",
        bounds=bounds,
        constraints=constraints,
    )

    return result.x if result.success else np.ones(n_assets) / n_assets


def hrp_portfolio(returns: pd.DataFrame) -> np.ndarray:
    """Calculate Hierarchical Risk Parity portfolio weights."""
    # Simplified HRP implementation
    corr = returns.corr()
    dist = np.sqrt((1 - corr) / 2)

    from scipy.cluster.hierarchy import linkage, dendrogram
    link = linkage(dist, "single")

    def get_quasi_diag(link):
        link = link.astype(int)
        sort_ix = pd.Series([link[-1, 0], link[-1, 1]])
        num_items = link[-1, 3]
        while sort_ix.max() >= num_items:
            sort_ix.index = range(0, len(sort_ix) * 2, 2)
            df0 = sort_ix[sort_ix >= num_items]
            i = df0.index
            j = df0.values - num_items
            sort_ix[i] = link[j, 0]
            sort_ix = pd.concat([sort_ix, pd.Series([link[j, 1]], index=[i[0] + 1])])
            sort_ix = sort_ix.sort_index()
        return sort_ix.tolist()

    sort_ix = get_quasi_diag(link)
    sorted_corr = corr.iloc[sort_ix, sort_ix]

    def get_recursive_var(cov, sort_ix):
        w = np.ones(len(sort_ix)) / len(sort_ix)
        if len(sort_ix) == 1:
            return w

        mid = len(sort_ix) // 2
        left = sort_ix[:mid]
        right = sort_ix[mid:]

        w_left = get_recursive_var(cov.iloc[left, left], left)
        w_right = get_recursive_var(cov.iloc[right, right], right)

        left_var = portfolio_variance(w_left, cov.iloc[left, left].values)
        right_var = portfolio_variance(w_right, cov.iloc[right, right].values)

        alpha = 1 - left_var / (left_var + right_var) if (left_var + right_var) > 0 else 0.5

        w[left] *= alpha
        w[right] *= (1 - alpha)
        return w

    return get_recursive_var(corr, sort_ix)


def equal_weight_portfolio(n_assets: int) -> np.ndarray:
    """Equal weight portfolio."""
    return np.ones(n_assets) / n_assets


def inverse_volatility_portfolio(returns: pd.DataFrame) -> np.ndarray:
    """Inverse volatility weighted portfolio."""
    vols = returns.std()
    inv_vols = 1 / vols
    return (inv_vols / inv_vols.sum()).values


def inverse_correlation_portfolio(returns: pd.DataFrame) -> np.ndarray:
    """Inverse correlation weighted portfolio."""
    corr = returns.corr()
    avg_corr = corr.mean()
    inv_corr = 1 / avg_corr
    return (inv_corr / inv_corr.sum()).values


def maximum_diversification_portfolio(
    expected_returns: np.ndarray,
    cov_matrix: np.ndarray,
) -> np.ndarray:
    """Maximum Diversification portfolio."""
    from scipy.optimize import minimize

    n_assets = len(expected_returns)

    def diversification_ratio(w):
        vol = portfolio_volatility(w, cov_matrix)
        if vol == 0:
            return 1e10
        weighted_vol = np.sum(w * np.sqrt(np.diag(cov_matrix)))
        return -weighted_vol / vol

    constraints = [{"type": "eq", "fun": lambda w: np.sum(w) - 1}]
    bounds = [(0, 1) for _ in range(n_assets)]

    result = minimize(
        diversification_ratio,
        x0=np.ones(n_assets) / n_assets,
        method="SLSQP",
        bounds=bounds,
        constraints=constraints,
    )

    return result.x if result.success else np.ones(n_assets) / n_assets


# --- Validation Utilities ---

def validate_price(price: Decimal | float | int) -> Decimal:
    """Validate and normalize price."""
    p = round_price(price)
    if p < MIN_PRICE:
        raise ValueError(f"Price {p} below minimum {MIN_PRICE}")
    if p > MAX_PRICE:
        raise ValueError(f"Price {p} above maximum {MAX_PRICE}")
    return p


def validate_quantity(quantity: Decimal | float | int) -> Decimal:
    """Validate and normalize quantity."""
    q = round_quantity(quantity)
    if q < MIN_QUANTITY:
        raise ValueError(f"Quantity {q} below minimum {MIN_QUANTITY}")
    if q > MAX_QUANTITY:
        raise ValueError(f"Quantity {q} above maximum {MAX_QUANTITY}")
    return q


def validate_percentage(
    pct: Decimal | float | int,
    min_val: Decimal | float = 0,
    max_val: Decimal | float = 1,
) -> Decimal:
    """Validate percentage is within bounds."""
    p = round_percentage(pct)
    if p < to_decimal(min_val):
        raise ValueError(f"Percentage {p} below minimum {min_val}")
    if p > to_decimal(max_val):
        raise ValueError(f"Percentage {p} above maximum {max_val}")
    return p


def validate_position_size(pct: Decimal | float | int) -> Decimal:
    """Validate position size percentage."""
    return validate_percentage(pct, 0, MAX_POSITION_SIZE_PCT)


def validate_leverage(leverage: Decimal | float | int) -> Decimal:
    """Validate portfolio leverage."""
    l = round_percentage(leverage)
    if l < Decimal("1"):
        raise ValueError(f"Leverage {l} must be >= 1")
    if l > MAX_PORTFOLIO_LEVERAGE:
        raise ValueError(f"Leverage {l} exceeds maximum {MAX_PORTFOLIO_LEVERAGE}")
    return l


def validate_symbol(symbol: str) -> str:
    """Validate trading symbol."""
    if not symbol or not isinstance(symbol, str):
        raise ValueError("Symbol must be a non-empty string")
    symbol = symbol.strip().upper()
    if len(symbol) > 20:
        raise ValueError(f"Symbol '{symbol}' exceeds maximum length of 20")
    if not all(c.isalnum() or c in ".-" for c in symbol):
        raise ValueError(f"Symbol '{symbol}' contains invalid characters")
    return symbol


def validate_currency(currency: str) -> str:
    """Validate ISO 4217 currency code."""
    if not currency or not isinstance(currency, str):
        raise ValueError("Currency must be a non-empty string")
    currency = currency.strip().upper()
    if len(currency) != 3:
        raise ValueError(f"Currency '{currency}' must be 3 characters (ISO 4217)")
    if not currency.isalpha():
        raise ValueError(f"Currency '{currency}' must contain only letters")
    return currency


def validate_exchange(exchange: str) -> str:
    """Validate exchange code."""
    if not exchange or not isinstance(exchange, str):
        raise ValueError("Exchange must be a non-empty string")
    exchange = exchange.strip().upper()
    if len(exchange) > 20:
        raise ValueError(f"Exchange '{exchange}' exceeds maximum length of 20")
    return exchange


# --- Collection Utilities ---

def chunked(seq: Sequence[T], size: int) -> list[list[T]]:
    """Split sequence into chunks of given size."""
    return [list(seq[i:i + size]) for i in range(0, len(seq), size)]


def flatten(nested: Sequence[Sequence[T]]) -> list[T]:
    """Flatten a sequence of sequences."""
    return [item for sublist in nested for item in sublist]


def unique_preserve_order(seq: Sequence[T]) -> list[T]:
    """Remove duplicates while preserving order."""
    seen = set()
    return [x for x in seq if not (x in seen or seen.add(x))]


# --- Pandas/NumPy Utilities ---

def ensure_datetime_index(index: pd.Index | pd.Series | pd.DataFrame) -> pd.DatetimeIndex:
    """Ensure index is a DatetimeIndex."""
    if isinstance(index, pd.DatetimeIndex):
        return index
    if isinstance(index, pd.Series):
        return pd.DatetimeIndex(index)
    if isinstance(index, pd.DataFrame):
        return pd.DatetimeIndex(index.index)
    return pd.DatetimeIndex(index)


def align_series(*series: pd.Series, method: str = "ffill") -> list[pd.Series]:
    """Align multiple series to common index."""
    if not series:
        return []
    all_index = series[0].index
    for s in series[1:]:
        all_index = all_index.union(s.index)
    return [s.reindex(all_index, method=method) for s in series]


def resample_to_frequency(
    df: pd.DataFrame | pd.Series,
    freq: str,
    agg: str | dict | None = None,
) -> pd.DataFrame | pd.Series:
    """Resample DataFrame/Series to target frequency."""
    if not isinstance(df.index, pd.DatetimeIndex):
        raise ValueError("Index must be DatetimeIndex for resampling")

    if agg is None:
        agg = {
            "open": "first",
            "high": "max",
            "low": "min",
            "close": "last",
            "volume": "sum",
        }

    return df.resample(freq).agg(agg)


# --- Path Utilities ---

def ensure_dir(path: str | Path) -> Path:
    """Ensure directory exists, create if needed."""
    p = Path(path)
    p.mkdir(parents=True, exist_ok=True)
    return p


def get_project_root() -> Path:
    """Get project root directory."""
    return Path(__file__).parent.parent.parent.parent.parent


def get_data_dir() -> Path:
    """Get data directory."""
    return get_project_root() / "data"


def get_config_dir() -> Path:
    """Get config directory."""
    return get_project_root() / "configs"


def get_logs_dir() -> Path:
    """Get logs directory."""
    return get_project_root() / "logs"


__all__ = [
    # ID Generation
    "generate_id",
    "generate_correlation_id",
    # Date/Time
    "now_utc",
    "now_ny",
    "now_london",
    "now_tokyo",
    "today_utc",
    "today_ny",
    "parse_datetime",
    "parse_date",
    "to_utc",
    "to_timezone",
    "start_of_day",
    "end_of_day",
    "is_market_hours",
    "is_trading_day",
    "next_trading_day",
    "previous_trading_day",
    "trading_days_between",
    "align_to_trading_calendar",
    # Decimal/Number
    "round_price",
    "round_quantity",
    "round_decimal",
    "round_percentage",
    "round_basis_points",
    "to_decimal",
    "clamp",
    "safe_divide",
    "bps_to_decimal",
    "decimal_to_bps",
    "pct_to_decimal",
    "decimal_to_pct",
    "percentage_change",
    # Returns
    "log_return",
    "simple_return",
    "annualize_return",
    "annualize_volatility",
    "sharpe_ratio",
    "sortino_ratio",
    "calmar_ratio",
    "max_drawdown",
    # Risk
    "var_historical",
    "var_parametric",
    "expected_shortfall",
    "correlation_matrix",
    "covariance_matrix",
    "portfolio_variance",
    "portfolio_volatility",
    "portfolio_return",
    # Optimization
    "efficient_frontier",
    "minimum_variance_portfolio",
    "maximum_sharpe_portfolio",
    "risk_parity_portfolio",
    "hrp_portfolio",
    "equal_weight_portfolio",
    "inverse_volatility_portfolio",
    "inverse_correlation_portfolio",
    "maximum_diversification_portfolio",
    # Validation
    "validate_price",
    "validate_quantity",
    "validate_percentage",
    "validate_position_size",
    "validate_leverage",
    "validate_symbol",
    "validate_currency",
    "validate_exchange",
    # Collections
    "chunked",
    "flatten",
    "unique_preserve_order",
    # Pandas/NumPy
    "ensure_datetime_index",
    "align_series",
    "resample_to_frequency",
    # Paths
    "ensure_dir",
    "get_project_root",
    "get_data_dir",
    "get_config_dir",
    "get_logs_dir",
]