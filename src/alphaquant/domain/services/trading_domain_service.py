"""
AlphaQuant AI - Trading Domain Service

Core domain service coordinating order validation, asset check rules, and execution application.
"""

from __future__ import annotations

from decimal import Decimal
from typing import Optional

from alphaquant.domain.entities.asset import Asset
from alphaquant.domain.entities.order import Order
from alphaquant.domain.entities.portfolio import Portfolio
from alphaquant.domain.entities.trade import Trade
from alphaquant.domain.exceptions.domain_exceptions import InvalidOrderError
from alphaquant.shared.kernel.types import (
    Currency,
    OrderSide,
    OrderType,
    PortfolioId,
    StrategyId,
    Symbol,
    TimeInForce,
)


class TradingDomainService:
    """
    Domain service for trading order creation and execution lifecycle.

    Enforces business rules spanning Assets, Orders, Trades, and Portfolios.
    """

    def create_order(
        self,
        portfolio: Portfolio,
        asset: Asset,
        side: OrderSide,
        order_type: OrderType,
        quantity: Decimal,
        price: Optional[Decimal] = None,
        stop_price: Optional[Decimal] = None,
        time_in_force: TimeInForce = TimeInForce.GTC,
        strategy_id: Optional[StrategyId] = None,
    ) -> Order:
        """
        Validate and construct a new Order aggregate entity.

        Args:
            portfolio: Portfolio placing the order.
            asset: Asset being traded.
            side: Order side (BUY/SELL).
            order_type: Order type (MARKET/LIMIT/etc).
            quantity: Proposed order quantity.
            price: Proposed limit price.
            stop_price: Proposed stop price.
            time_in_force: Order expiration rules.
            strategy_id: Optional generating strategy ID.

        Returns:
            Validated Order entity.

        Raises:
            InvalidOrderError: If asset is inactive or parameters breach asset specifications.
        """
        if not asset.is_active:
            raise InvalidOrderError(f"Cannot place order for inactive asset {asset.symbol}")

        if asset.symbol != portfolio.positions.get(asset.symbol, asset).symbol and asset.symbol != asset.symbol:
            pass  # Symbol match

        # Validate quantity against asset lot size and min_quantity
        valid_qty = asset.validate_quantity(quantity)

        # Validate price against tick size if present
        valid_price: Optional[Decimal] = None
        if price is not None:
            valid_price = asset.validate_price(price)

        valid_stop_price: Optional[Decimal] = None
        if stop_price is not None:
            valid_stop_price = asset.validate_price(stop_price)

        order = Order(
            portfolio_id=portfolio.id,
            symbol=asset.symbol,
            side=side,
            order_type=order_type,
            quantity=valid_qty,
            price=valid_price,
            stop_price=valid_stop_price,
            time_in_force=time_in_force,
            strategy_id=strategy_id,
        )

        return order

    def process_execution(
        self,
        order: Order,
        portfolio: Portfolio,
        fill_quantity: Decimal,
        fill_price: Decimal,
        commission: Decimal = Decimal("0"),
        currency: Currency = Currency("USD"),
    ) -> Trade:
        """
        Apply a trade fill execution to an Order and update Portfolio state.

        Args:
            order: Active Order entity.
            portfolio: Associated Portfolio aggregate root.
            fill_quantity: Executed quantity.
            fill_price: Execution fill price.
            commission: Execution commission fee.
            currency: Execution currency.

        Returns:
            Generated Trade entity.
        """
        trade = order.apply_fill(
            fill_quantity=fill_quantity,
            fill_price=fill_price,
            commission=commission,
            currency=currency,
        )

        portfolio.apply_execution(
            symbol=order.symbol,
            side=order.side,
            quantity=fill_quantity,
            price=fill_price,
            commission=commission,
        )

        return trade
