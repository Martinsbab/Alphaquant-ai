"""
AlphaQuant AI - Backtesting Liquidity Models & Level-2 Order Book Module

Provides depth-of-market (DOM) order book matching engine and liquidity models:
1. VolumePercentageLiquidityModel (Caps fill quantity to % of bar volume)
2. OrderBookLiquidityModel (L2 Depth-of-Market order book matching across multiple levels)
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple


@dataclass
class OrderBookLevel:
    """Represents a single price level in the limit order book."""

    price: float
    quantity: float


@dataclass
class OrderBookFill:
    """Represents a fill slice matched at a specific order book price level."""

    price: float
    quantity: float
    level_index: int


class OrderBook:
    """
    Level-2 Limit Order Book Depth-of-Market (DOM) Engine.

    Maintains bid (BUY depth) and ask (SELL depth) price ladders sorted by price priority.
    Matches incoming market or aggressive limit orders through multiple order book levels.
    """

    def __init__(self) -> None:
        self.bids: List[OrderBookLevel] = []  # Sorted descending by price
        self.asks: List[OrderBookLevel] = []  # Sorted ascending by price

    def add_bid(self, price: float, quantity: float) -> None:
        """Add a bid level (BUY depth) to the order book."""
        self.bids.append(OrderBookLevel(price=price, quantity=quantity))
        self.bids.sort(key=lambda x: x.price, reverse=True)

    def add_ask(self, price: float, quantity: float) -> None:
        """Add an ask level (SELL depth) to the order book."""
        self.asks.append(OrderBookLevel(price=price, quantity=quantity))
        self.asks.sort(key=lambda x: x.price, reverse=False)

    def clear(self) -> None:
        """Clear all order book levels."""
        self.bids.clear()
        self.asks.clear()

    @classmethod
    def create_synthetic_book(
        cls,
        mid_price: float,
        spread_pips: float = 1.0,
        pip_size: float = 0.0001,
        levels: int = 5,
        depth_per_level: float = 100000.0,
    ) -> OrderBook:
        """
        Create a synthetic Level-2 order book depth for testing / backtesting.
        """
        book = cls()
        half_spread = (spread_pips * pip_size) / 2.0
        best_bid = mid_price - half_spread
        best_ask = mid_price + half_spread

        for i in range(levels):
            bid_price = best_bid - (i * pip_size)
            ask_price = best_ask + (i * pip_size)
            book.add_bid(price=round(bid_price, 5), quantity=depth_per_level)
            book.add_ask(price=round(ask_price, 5), quantity=depth_per_level)

        return book

    def match_order(
        self,
        is_buy: bool,
        requested_quantity: float,
    ) -> Tuple[List[OrderBookFill], float, float, float]:
        """
        Match an incoming order against order book depth.

        Args:
            is_buy: True to buy against ask levels, False to sell against bid levels.
            requested_quantity: Quantity requested.

        Returns:
            Tuple of (fills_list, total_filled_qty, vwap_price, unfilled_qty)
        """
        levels = self.asks if is_buy else self.bids
        fills: List[OrderBookFill] = []

        rem_qty = requested_quantity
        total_filled = 0.0
        total_notional = 0.0

        for idx, level in enumerate(levels):
            if rem_qty <= 1e-8:
                break

            if level.quantity <= 0:
                continue

            fill_qty = min(rem_qty, level.quantity)
            level.quantity -= fill_qty
            rem_qty -= fill_qty
            total_filled += fill_qty
            total_notional += fill_qty * level.price

            fills.append(OrderBookFill(price=level.price, quantity=fill_qty, level_index=idx + 1))

        vwap = (total_notional / total_filled) if total_filled > 0 else 0.0
        return fills, total_filled, round(vwap, 5), rem_qty


class AbstractLiquidityModel(ABC):
    """Abstract Base Class for market liquidity models."""

    @abstractmethod
    def get_max_fill_quantity(self, bar_volume: float, requested_quantity: float) -> float:
        """Get maximum allowed fill quantity based on bar liquidity."""
        pass


class VolumePercentageLiquidityModel(AbstractLiquidityModel):
    """Caps order execution to a maximum percentage of market bar volume (default 10%)."""

    def __init__(self, max_volume_pct: float = 0.10) -> None:
        self.max_volume_pct = max_volume_pct

    def get_max_fill_quantity(self, bar_volume: float, requested_quantity: float) -> float:
        if bar_volume <= 0:
            return 0.0
        max_fill = bar_volume * self.max_volume_pct
        return min(requested_quantity, max_fill)


class OrderBookLiquidityModel(AbstractLiquidityModel):
    """
    Level-2 Order Book Depth-of-Market Liquidity Model.

    Simulates realistic order execution sweeping through multiple order book price levels.
    """

    def __init__(self, order_book: Optional[OrderBook] = None) -> None:
        self.order_book = order_book or OrderBook()

    def set_order_book(self, order_book: OrderBook) -> None:
        """Set active order book depth."""
        self.order_book = order_book

    def get_max_fill_quantity(self, bar_volume: float, requested_quantity: float) -> float:
        """Returns maximum fill quantity available across all order book levels."""
        total_depth = sum(lvl.quantity for lvl in self.order_book.asks)
        return min(requested_quantity, total_depth)

    def execute_against_order_book(
        self,
        is_buy: bool,
        requested_quantity: float,
    ) -> Tuple[List[OrderBookFill], float, float, float]:
        """
        Execute order sweeping through order book levels.

        Returns:
            Tuple of (fills_list, total_filled, vwap_price, unfilled_qty)
        """
        return self.order_book.match_order(is_buy=is_buy, requested_quantity=requested_quantity)


__all__ = [
    "AbstractLiquidityModel",
    "VolumePercentageLiquidityModel",
    "OrderBookLevel",
    "OrderBookFill",
    "OrderBook",
    "OrderBookLiquidityModel",
]
