"""
AlphaQuant AI - Input & Data Validators

Production-grade validators for financial values, parameters, data structures,
symbols, currencies, and pandas DataFrames.
"""

from __future__ import annotations

import re
from decimal import Decimal
from typing import Any, Optional, Sequence
from uuid import UUID
import numpy as np
import pandas as pd

from alphaquant.shared.utils.constants import (
    MAX_POSITION_SIZE_PCT,
    MAX_PRICE,
    MAX_QUANTITY,
    MAX_SYMBOL_LENGTH,
    MIN_PRICE,
    MIN_QUANTITY,
)
from alphaquant.shared.utils.exceptions import UtilityValidationError


def validate_price(price: Decimal | float | int, param_name: str = "price") -> Decimal:
    """
    Validate and normalize price value.

    Args:
        price: Numeric price input.
        param_name: Parameter name for error messages.

    Returns:
        Validated Decimal price.

    Raises:
        UtilityValidationError: If price is outside allowed boundaries [MIN_PRICE, MAX_PRICE].
    """
    try:
        p = Decimal(str(price))
    except Exception as e:
        raise UtilityValidationError(f"Invalid price value for '{param_name}': {price}", parameter=param_name, value=price) from e

    if p < MIN_PRICE:
        raise UtilityValidationError(
            f"Price '{param_name}' ({p}) below minimum threshold {MIN_PRICE}",
            parameter=param_name,
            value=p,
        )
    if p > MAX_PRICE:
        raise UtilityValidationError(
            f"Price '{param_name}' ({p}) exceeds maximum threshold {MAX_PRICE}",
            parameter=param_name,
            value=p,
        )
    return p


def validate_quantity(quantity: Decimal | float | int, param_name: str = "quantity") -> Decimal:
    """
    Validate and normalize quantity value.

    Args:
        quantity: Numeric quantity input.
        param_name: Parameter name for error messages.

    Returns:
        Validated Decimal quantity.

    Raises:
        UtilityValidationError: If quantity is outside allowed boundaries [MIN_QUANTITY, MAX_QUANTITY].
    """
    try:
        q = Decimal(str(quantity))
    except Exception as e:
        raise UtilityValidationError(f"Invalid quantity value for '{param_name}': {quantity}", parameter=param_name, value=quantity) from e

    if q < MIN_QUANTITY:
        raise UtilityValidationError(
            f"Quantity '{param_name}' ({q}) below minimum threshold {MIN_QUANTITY}",
            parameter=param_name,
            value=q,
        )
    if q > MAX_QUANTITY:
        raise UtilityValidationError(
            f"Quantity '{param_name}' ({q}) exceeds maximum threshold {MAX_QUANTITY}",
            parameter=param_name,
            value=q,
        )
    return q


def validate_percentage(
    pct: Decimal | float | int,
    min_val: float = 0.0,
    max_val: float = 1.0,
    param_name: str = "percentage",
) -> Decimal:
    """
    Validate that percentage decimal is within [min_val, max_val].

    Args:
        pct: Percentage input as decimal (e.g. 0.05 = 5%).
        min_val: Minimum allowed boundary.
        max_val: Maximum allowed boundary.
        param_name: Parameter name for errors.

    Returns:
        Validated Decimal percentage.
    """
    try:
        val = Decimal(str(pct))
    except Exception as e:
        raise UtilityValidationError(f"Invalid percentage for '{param_name}': {pct}", parameter=param_name, value=pct) from e

    if val < Decimal(str(min_val)) or val > Decimal(str(max_val)):
        raise UtilityValidationError(
            f"Percentage '{param_name}' ({val}) outside allowed range [{min_val}, {max_val}]",
            parameter=param_name,
            value=val,
        )
    return val


def validate_position_size(pct: Decimal | float | int) -> Decimal:
    """
    Validate position weight percentage against system max position limit.

    Args:
        pct: Proposed position weight decimal (e.g. 0.15 = 15%).

    Returns:
        Validated position weight Decimal.
    """
    return validate_percentage(pct, min_val=0.0, max_val=MAX_POSITION_SIZE_PCT, param_name="position_size")


def validate_symbol(symbol: str) -> str:
    """
    Validate ticker symbol format.

    Args:
        symbol: Input symbol string.

    Returns:
        Cleaned uppercase symbol string.

    Raises:
        UtilityValidationError: If symbol is empty, too long, or contains illegal characters.
    """
    if not symbol or not isinstance(symbol, str):
        raise UtilityValidationError("Symbol must be a non-empty string", parameter="symbol", value=symbol)

    cleaned = symbol.strip().upper()
    if len(cleaned) > MAX_SYMBOL_LENGTH:
        raise UtilityValidationError(f"Symbol '{cleaned}' exceeds max length of {MAX_SYMBOL_LENGTH}", parameter="symbol", value=cleaned)

    if not re.match(r"^[A-Z0-9\.\-]+$", cleaned):
        raise UtilityValidationError(f"Symbol '{cleaned}' contains invalid characters", parameter="symbol", value=cleaned)

    return cleaned


def validate_currency(currency: str) -> str:
    """
    Validate ISO 4217 currency code format.

    Args:
        currency: 3-character currency code (e.g. USD, EUR).

    Returns:
        Cleaned uppercase 3-letter currency string.
    """
    if not currency or not isinstance(currency, str):
        raise UtilityValidationError("Currency must be a non-empty string", parameter="currency", value=currency)

    cleaned = currency.strip().upper()
    if len(cleaned) != 3 or not cleaned.isalpha():
        raise UtilityValidationError(f"Invalid ISO 4217 currency code: '{currency}'", parameter="currency", value=currency)

    return cleaned


def validate_uuid(value: str) -> str:
    """
    Validate UUID string format.

    Args:
        value: Input string representation of UUID.

    Returns:
        Valid UUID string.
    """
    try:
        UUID(value)
        return value
    except Exception as e:
        raise UtilityValidationError(f"Invalid UUID string format: '{value}'", parameter="uuid", value=value) from e


def validate_email(email: str) -> str:
    """
    Validate email address format.

    Args:
        email: Email address string.

    Returns:
        Lowercased valid email address.
    """
    if not email or not isinstance(email, str):
        raise UtilityValidationError("Email must be a non-empty string", parameter="email", value=email)

    cleaned = email.strip().lower()
    if not re.match(r"^[^@]+@[^@]+\.[^@]+$", cleaned):
        raise UtilityValidationError(f"Invalid email address: '{email}'", parameter="email", value=email)

    return cleaned


def validate_price_series(series: pd.Series, param_name: str = "prices") -> pd.Series:
    """
    Validate pandas price series for NaNs, non-positive values, or invalid types.

    Args:
        series: Pandas Series containing asset prices.
        param_name: Parameter name for errors.

    Returns:
        Validated pandas Series.
    """
    if not isinstance(series, pd.Series):
        raise UtilityValidationError(f"'{param_name}' must be a pandas Series", parameter=param_name)

    if series.empty:
        raise UtilityValidationError(f"'{param_name}' Series cannot be empty", parameter=param_name)

    if series.isnull().any():
        raise UtilityValidationError(f"'{param_name}' Series contains NaN / null values", parameter=param_name)

    if (series <= 0).any():
        raise UtilityValidationError(f"'{param_name}' Series contains non-positive values", parameter=param_name)

    return series


__all__ = [
    "validate_price",
    "validate_quantity",
    "validate_percentage",
    "validate_position_size",
    "validate_symbol",
    "validate_currency",
    "validate_uuid",
    "validate_email",
    "validate_price_series",
]
