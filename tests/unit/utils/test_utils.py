"""
Unit tests for AlphaQuant AI utilities package.
"""

from datetime import date, datetime
from decimal import Decimal
import pandas as pd
import pytest

from alphaquant.shared.utils import (
    FormattingError,
    InvalidTimezoneError,
    TimeFormatError,
    UtilityError,
    UtilityValidationError,
    annualize_return,
    annualize_volatility,
    bps_to_decimal,
    chunked,
    clamp,
    decimal_to_bps,
    deep_update,
    end_of_day,
    flatten,
    is_market_hours,
    is_trading_day,
    log_async_execution_time,
    log_execution_time,
    log_return,
    mask_dict_secrets,
    mask_secret,
    max_drawdown,
    next_trading_day,
    now_ny,
    now_utc,
    parse_date,
    parse_datetime,
    percentage_change,
    previous_trading_day,
    round_decimal,
    round_price,
    round_quantity,
    safe_divide,
    sharpe_ratio,
    simple_return,
    sortino_ratio,
    start_of_day,
    to_timezone,
    to_utc,
    trading_days_between,
    unique_preserve_order,
    validate_currency,
    validate_email,
    validate_percentage,
    validate_position_size,
    validate_price,
    validate_price_series,
    validate_quantity,
    validate_symbol,
    validate_uuid,
)


class TestTimeUtils:
    def test_now_and_timezone_conversions(self) -> None:
        utc = now_utc()
        assert utc.tzinfo is not None

        ny = now_ny()
        assert ny.tzinfo is not None

        converted_ny = to_timezone(utc, "America/New_York")
        assert converted_ny.tzinfo is not None

        back_to_utc = to_utc(converted_ny)
        assert back_to_utc.hour == utc.hour

    def test_parse_datetime_and_date(self) -> None:
        dt_str = "2026-08-01 15:30:00"
        dt = parse_datetime(dt_str)
        assert dt.year == 2026
        assert dt.month == 8
        assert dt.day == 1

        d = parse_date(dt_str)
        assert d == date(2026, 8, 1)

        with pytest.raises(TimeFormatError):
            parse_datetime("invalid-date-string")

        with pytest.raises(InvalidTimezoneError):
            to_timezone(utc := now_utc(), "Invalid/Timezone_Name")

    def test_start_and_end_of_day(self) -> None:
        d = date(2026, 8, 1)
        sod = start_of_day(d)
        eod = end_of_day(d)
        assert sod.hour == 0 and sod.minute == 0
        assert eod.hour == 23 and eod.minute == 59

    def test_trading_calendar_helpers(self) -> None:
        weekday = date(2026, 8, 3)  # Monday
        weekend = date(2026, 8, 2)  # Sunday
        assert is_trading_day(weekday) is True
        assert is_trading_day(weekend) is False

        nxt = next_trading_day(weekend)
        assert nxt == weekday

        prev = previous_trading_day(weekday)
        assert prev == date(2026, 7, 31)  # Friday

        days = trading_days_between(date(2026, 8, 3), date(2026, 8, 7))
        assert days == 5


class TestValidators:
    def test_price_and_quantity_validators(self) -> None:
        p = validate_price("150.25")
        assert p == Decimal("150.25")

        with pytest.raises(UtilityValidationError):
            validate_price("-10")

        q = validate_quantity(100)
        assert q == Decimal("100")

        with pytest.raises(UtilityValidationError):
            validate_quantity(0)

    def test_percentage_and_position_size(self) -> None:
        pct = validate_percentage("0.15")
        assert pct == Decimal("0.15")

        with pytest.raises(UtilityValidationError):
            validate_percentage("1.5")

        pos = validate_position_size("0.20")
        assert pos == Decimal("0.20")

    def test_string_validators(self) -> None:
        sym = validate_symbol("aapl ")
        assert sym == "AAPL"

        with pytest.raises(UtilityValidationError):
            validate_symbol("INVALID SYMBOL!@#")

        curr = validate_currency("usd")
        assert curr == "USD"

        email = validate_email("USER@AlphaQuant.AI")
        assert email == "user@alphaquant.ai"

        uid = validate_uuid("12345678-1234-5678-1234-567812345678")
        assert uid == "12345678-1234-5678-1234-567812345678"

    def test_pandas_series_validator(self) -> None:
        s = pd.Series([100.0, 102.5, 101.0, 104.0])
        valid_s = validate_price_series(s)
        assert len(valid_s) == 4

        with pytest.raises(UtilityValidationError):
            validate_price_series(pd.Series([100.0, None, 102.0]))


class TestHelpers:
    def test_math_and_rounding_helpers(self) -> None:
        r_p = round_price("150.123456789")
        assert r_p == Decimal("150.12345679")

        cl = clamp(15, 0, 10)
        assert cl == Decimal("10")

        sd = safe_divide(10, 0, default=5)
        assert sd == Decimal("5")

        change = percentage_change(100, 110)
        assert change == Decimal("0.1")

        assert bps_to_decimal(100) == Decimal("0.01")
        assert decimal_to_bps("0.01") == Decimal("100")

    def test_financial_analytics_helpers(self) -> None:
        prices = pd.Series([100.0, 105.0, 102.0, 108.0, 112.0])
        returns = simple_return(prices).dropna()

        ann_ret = annualize_return(returns)
        assert ann_ret > 0

        ann_vol = annualize_volatility(returns)
        assert ann_vol > 0

        sr = sharpe_ratio(returns)
        assert isinstance(sr, float)

        mdd, start, end = max_drawdown(returns)
        assert mdd <= 0.0

    def test_collection_helpers(self) -> None:
        c = chunked([1, 2, 3, 4, 5], 2)
        assert c == [[1, 2], [3, 4], [5]]

        fl = flatten([[1, 2], [3, 4]])
        assert fl == [1, 2, 3, 4]

        u = unique_preserve_order([3, 1, 2, 1, 3])
        assert u == [3, 1, 2]

        d1 = {"a": 1, "b": {"c": 2}}
        d2 = {"b": {"d": 3}}
        updated = deep_update(d1, d2)
        assert updated == {"a": 1, "b": {"c": 2, "d": 3}}


class TestLoggingUtils:
    def test_secret_masking(self) -> None:
        secret = "secret_api_key_12345"
        masked = mask_secret(secret, visible_chars=4)
        assert masked.endswith("2345")
        assert masked.startswith("****")

        data = {"username": "admin", "password": "super_secret_password"}
        masked_dict = mask_dict_secrets(data)
        assert masked_dict["username"] == "admin"
        assert masked_dict["password"].startswith("*")

    def test_execution_time_decorators(self) -> None:
        @log_execution_time()
        def sample_func(x: int) -> int:
            return x * 2

        assert sample_func(5) == 10

        @log_async_execution_time()
        async def async_func(x: int) -> int:
            return x * 3

        import asyncio
        res = asyncio.run(async_func(4))
        assert res == 12
