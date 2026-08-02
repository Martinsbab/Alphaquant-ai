"""
AlphaQuant AI - Time Utilities

Production-grade utilities for timezone conversion, trading calendar checks,
and date/time calculations.
"""

from __future__ import annotations

from datetime import date, datetime, timedelta
from typing import List, Optional, Sequence
import pendulum
from pendulum.exceptions import PendulumException

from alphaquant.shared.utils.constants import (
    TIMEZONE_LONDON,
    TIMEZONE_NY,
    TIMEZONE_TOKYO,
    TIMEZONE_UTC,
)
from alphaquant.shared.utils.exceptions import InvalidTimezoneError, TimeFormatError


def now_utc() -> datetime:
    """
    Get current UTC datetime with timezone info.

    Returns:
        Timezone-aware UTC datetime.
    """
    return pendulum.now(TIMEZONE_UTC)


def now_ny() -> datetime:
    """
    Get current New York datetime with timezone info.

    Returns:
        Timezone-aware New York datetime.
    """
    return pendulum.now(TIMEZONE_NY)


def now_london() -> datetime:
    """
    Get current London datetime with timezone info.

    Returns:
        Timezone-aware London datetime.
    """
    return pendulum.now(TIMEZONE_LONDON)


def now_tokyo() -> datetime:
    """
    Get current Tokyo datetime with timezone info.

    Returns:
        Timezone-aware Tokyo datetime.
    """
    return pendulum.now(TIMEZONE_TOKYO)


def today_utc() -> date:
    """
    Get current UTC date.

    Returns:
        UTC date object.
    """
    return now_utc().date()


def today_ny() -> date:
    """
    Get current New York date.

    Returns:
        New York date object.
    """
    return now_ny().date()


def parse_datetime(value: str | datetime | date, tz: str = TIMEZONE_UTC) -> datetime:
    """
    Parse a datetime object or string into a timezone-aware datetime.

    Args:
        value: Input string, date, or datetime.
        tz: Target timezone name (default: 'UTC').

    Returns:
        Timezone-aware datetime object.

    Raises:
        TimeFormatError: If parsing fails.
        InvalidTimezoneError: If timezone is invalid.
    """
    try:
        target_tz = pendulum.timezone(tz)
    except Exception as e:
        raise InvalidTimezoneError(tz) from e

    if isinstance(value, datetime):
        return to_timezone(value, tz)
    if isinstance(value, date):
        return pendulum.datetime(value.year, value.month, value.day, tz=tz)

    try:
        dt = pendulum.parse(value, tz=target_tz)
        if not isinstance(dt, datetime):
            raise TimeFormatError(str(value))
        return dt
    except Exception as e:
        raise TimeFormatError(str(value)) from e


def parse_date(value: str | datetime | date) -> date:
    """
    Parse a date object or string into a date.

    Args:
        value: Input string, date, or datetime.

    Returns:
        Date object.
    """
    if isinstance(value, date) and not isinstance(value, datetime):
        return value
    if isinstance(value, datetime):
        return value.date()
    return parse_datetime(value).date()


def to_utc(dt: datetime) -> datetime:
    """
    Convert datetime to UTC timezone.

    Args:
        dt: Input datetime.

    Returns:
        Timezone-aware UTC datetime.
    """
    if dt.tzinfo is None:
        return pendulum.instance(dt).replace(tzinfo=TIMEZONE_UTC)
    return dt.astimezone(pendulum.timezone(TIMEZONE_UTC))


def to_timezone(dt: datetime, tz: str) -> datetime:
    """
    Convert datetime to target timezone.

    Args:
        dt: Input datetime.
        tz: Target timezone name.

    Returns:
        Timezone-aware datetime in target timezone.
    """
    try:
        target_tz = pendulum.timezone(tz)
    except Exception as e:
        raise InvalidTimezoneError(tz) from e

    if dt.tzinfo is None:
        return pendulum.instance(dt).replace(tzinfo=target_tz)
    return dt.astimezone(target_tz)


def start_of_day(dt: datetime | date, tz: str = TIMEZONE_UTC) -> datetime:
    """
    Get start of day (00:00:00.000000) for given date/datetime.

    Args:
        dt: Input date or datetime.
        tz: Timezone for boundary.

    Returns:
        Start of day datetime.
    """
    if isinstance(dt, date) and not isinstance(dt, datetime):
        return pendulum.datetime(dt.year, dt.month, dt.day, tz=tz)
    p_dt = pendulum.instance(dt) if dt.tzinfo else pendulum.instance(dt).replace(tzinfo=tz)
    return p_dt.start_of("day")


def end_of_day(dt: datetime | date, tz: str = TIMEZONE_UTC) -> datetime:
    """
    Get end of day (23:59:59.999999) for given date/datetime.

    Args:
        dt: Input date or datetime.
        tz: Timezone for boundary.

    Returns:
        End of day datetime.
    """
    if isinstance(dt, date) and not isinstance(dt, datetime):
        return pendulum.datetime(dt.year, dt.month, dt.day, 23, 59, 59, 999999, tz=tz)
    p_dt = pendulum.instance(dt) if dt.tzinfo else pendulum.instance(dt).replace(tzinfo=tz)
    return p_dt.end_of("day")


def is_market_hours(
    dt: Optional[datetime] = None, tz: str = TIMEZONE_NY
) -> bool:
    """
    Check if a datetime falls within standard US equities market hours (09:30 - 16:00 ET, Mon-Fri).

    Args:
        dt: Datetime to test (defaults to current time).
        tz: Market timezone (default: America/New_York).

    Returns:
        True if within market hours, False otherwise.
    """
    ref_dt = dt or now_utc()
    ny_dt = to_timezone(ref_dt, tz)

    if ny_dt.weekday() >= 5:  # Saturday = 5, Sunday = 6
        return False

    market_open = ny_dt.replace(hour=9, minute=30, second=0, microsecond=0)
    market_close = ny_dt.replace(hour=16, minute=0, second=0, microsecond=0)

    return market_open <= ny_dt <= market_close


def is_trading_day(dt: datetime | date, holidays: Optional[Sequence[date]] = None) -> bool:
    """
    Check if date is a weekday and not in holidays list.

    Args:
        dt: Date or datetime.
        holidays: Optional sequence of holiday dates.

    Returns:
        True if trading day, False otherwise.
    """
    target_date = dt if isinstance(dt, date) else dt.date()
    if target_date.weekday() >= 5:
        return False
    if holidays and target_date in holidays:
        return False
    return True


def next_trading_day(dt: datetime | date, holidays: Optional[Sequence[date]] = None) -> date:
    """
    Find next valid trading day following specified date.

    Args:
        dt: Reference date.
        holidays: Optional list of holidays.

    Returns:
        Next trading date.
    """
    curr = (dt if isinstance(dt, date) else dt.date()) + timedelta(days=1)
    while not is_trading_day(curr, holidays):
        curr += timedelta(days=1)
    return curr


def previous_trading_day(dt: datetime | date, holidays: Optional[Sequence[date]] = None) -> date:
    """
    Find previous valid trading day preceding specified date.

    Args:
        dt: Reference date.
        holidays: Optional list of holidays.

    Returns:
        Previous trading date.
    """
    curr = (dt if isinstance(dt, date) else dt.date()) - timedelta(days=1)
    while not is_trading_day(curr, holidays):
        curr -= timedelta(days=1)
    return curr


def trading_days_between(
    start: datetime | date,
    end: datetime | date,
    holidays: Optional[Sequence[date]] = None,
) -> int:
    """
    Count total trading days between start and end dates inclusive.

    Args:
        start: Start date.
        end: End date.
        holidays: Optional holidays sequence.

    Returns:
        Total number of trading days.
    """
    s_date = start if isinstance(start, date) else start.date()
    e_date = end if isinstance(end, date) else end.date()
    count = 0
    curr = s_date
    while curr <= e_date:
        if is_trading_day(curr, holidays):
            count += 1
        curr += timedelta(days=1)
    return count


__all__ = [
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
]
