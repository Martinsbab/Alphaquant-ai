"""
AlphaQuant AI - Backtesting Commission Engine Module

Provides abstract commission contracts, 4 dedicated commission models:
1. FixedCommissionModel (Fixed per-trade / per-share fee, e.g. $7.00)
2. PercentageCommissionModel (Percentage of trade notional value, e.g. 0.10%)
3. PerLotCommissionModel (Fixed fee per standard lot, e.g. $7.00 / lot)
4. BrokerSpecificCommissionModel (Interactive Brokers, Crypto Maker/Taker, Forex ECN, Zero-Commission)

and CommissionEngine orchestrator for Net PnL accounting (Gross PnL - Commission = Net PnL).
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Dict, Optional


class AbstractCommissionModel(ABC):
    """Abstract Base Class for commission models."""

    @abstractmethod
    def calculate_commission(
        self,
        price: float,
        quantity: float,
        is_maker: bool = False,
        symbol: Optional[str] = None,
    ) -> float:
        """
        Calculate commission fee for a trade execution.

        Args:
            price: Execution price.
            quantity: Execution quantity.
            is_maker: True for limit maker orders, False for market taker orders.
            symbol: Ticker symbol.

        Returns:
            Commission fee in currency units.
        """
        pass

    def calculate_net_pnl(self, gross_pnl: float, commission_fee: float) -> float:
        """Calculate net trade PnL after deducting commission fees."""
        return gross_pnl - commission_fee


class FixedCommissionModel(AbstractCommissionModel):
    """
    Fixed per-trade or per-share commission model.
    E.g. $7.00 flat fee per trade execution.
    """

    def __init__(
        self,
        fixed_fee: float = 7.00,
        per_share: Optional[float] = None,
        min_fee: float = 0.0,
    ) -> None:
        self.fixed_fee = fixed_fee
        self.per_share = per_share
        self.min_fee = min_fee

    def calculate_commission(
        self,
        price: float,
        quantity: float,
        is_maker: bool = False,
        symbol: Optional[str] = None,
    ) -> float:
        if self.per_share is not None:
            fee = quantity * self.per_share
            return max(self.min_fee, fee)
        return max(self.min_fee, self.fixed_fee)


# Alias for backward compatibility
FixedPerShareCommissionModel = FixedCommissionModel


class PercentageCommissionModel(AbstractCommissionModel):
    """
    Percentage of trade notional value commission model (e.g. 0.10% = 0.0010).
    """

    def __init__(
        self,
        pct: float = 0.0010,
        min_fee: float = 0.0,
        max_fee: Optional[float] = None,
    ) -> None:
        self.pct = pct
        self.min_fee = min_fee
        self.max_fee = max_fee

    def calculate_commission(
        self,
        price: float,
        quantity: float,
        is_maker: bool = False,
        symbol: Optional[str] = None,
    ) -> float:
        notional = price * quantity
        fee = notional * self.pct
        fee = max(self.min_fee, fee)
        if self.max_fee is not None:
            fee = min(self.max_fee, fee)
        return fee


class PerLotCommissionModel(AbstractCommissionModel):
    """
    Per-lot commission model for Forex / Futures contracts.
    E.g. $7.00 per standard lot (100,000 units), scaled proportionally for fractional lots.
    """

    def __init__(
        self,
        fee_per_lot: float = 7.00,
        lot_size: float = 100000.0,
        min_fee: float = 0.0,
    ) -> None:
        self.fee_per_lot = fee_per_lot
        self.lot_size = lot_size
        self.min_fee = min_fee

    def calculate_commission(
        self,
        price: float,
        quantity: float,
        is_maker: bool = False,
        symbol: Optional[str] = None,
    ) -> float:
        num_lots = quantity / self.lot_size
        fee = num_lots * self.fee_per_lot
        return max(self.min_fee, fee)


class BrokerSpecificCommissionModel(AbstractCommissionModel):
    """
    Broker-specific commission schedules:
    - INTERACTIVE_BROKERS: $0.0035 / share (min $0.35, max 1.0% of trade value)
    - CRYPTO: Tiered Maker (0.075%) / Taker (0.15%)
    - FOREX_ECN: $7.00 per standard lot
    - ZERO_COMMISSION: $0.00 fee
    """

    def __init__(
        self,
        broker_name: str = "INTERACTIVE_BROKERS",
        tier: str = "TIERED",
        maker_pct: float = 0.0005,
        taker_pct: float = 0.0015,
    ) -> None:
        self.broker_name = broker_name.upper()
        self.tier = tier.upper()
        self.maker_pct = maker_pct
        self.taker_pct = taker_pct

    def calculate_commission(
        self,
        price: float,
        quantity: float,
        is_maker: bool = False,
        symbol: Optional[str] = None,
    ) -> float:
        notional = price * quantity

        if "INTERACTIVE" in self.broker_name or "IBKR" in self.broker_name:
            if self.tier == "FIXED":
                return max(1.00, quantity * 0.005)
            # Tiered: $0.0035/share, min $0.35, max 1% of notional
            fee = max(0.35, quantity * 0.0035)
            return min(notional * 0.01, fee)

        if "CRYPTO" in self.broker_name or "BINANCE" in self.broker_name:
            rate = self.maker_pct if is_maker else self.taker_pct
            return notional * rate

        if "FOREX" in self.broker_name or "ECN" in self.broker_name:
            lots = quantity / 100000.0
            return max(0.50, lots * 7.00)

        if "ZERO" in self.broker_name:
            return 0.0

        rate = self.maker_pct if is_maker else self.taker_pct
        return notional * rate


# Alias for backward compatibility
MakerTakerCommissionModel = BrokerSpecificCommissionModel


class CommissionEngine:
    """
    Commission Engine orchestrating trade commission calculation and Net PnL breakdown:
    Gross PnL - Total Commission = Net PnL
    """

    def __init__(self, default_model: Optional[AbstractCommissionModel] = None) -> None:
        self.model = default_model or FixedCommissionModel(fixed_fee=7.00)

    def calculate_trade_pnl(
        self,
        entry_price: float,
        exit_price: float,
        quantity: float,
        is_long: bool = True,
        commission_model: Optional[AbstractCommissionModel] = None,
    ) -> Dict[str, float]:
        """
        Calculate complete trade PnL accounting breakdown.

        Args:
            entry_price: Entry execution price.
            exit_price: Exit execution price.
            quantity: Position quantity.
            is_long: True for LONG position, False for SHORT position.
            commission_model: Optional model override.

        Returns:
            Dict containing 'gross_pnl', 'entry_commission', 'exit_commission',
            'total_commission', and 'net_pnl'.
        """
        model = commission_model or self.model

        # 1. Gross PnL
        if is_long:
            gross_pnl = (exit_price - entry_price) * quantity
        else:
            gross_pnl = (entry_price - exit_price) * quantity

        # 2. Entry & Exit Commissions
        entry_comm = model.calculate_commission(price=entry_price, quantity=quantity, is_maker=False)
        exit_comm = model.calculate_commission(price=exit_price, quantity=quantity, is_maker=False)
        total_comm = entry_comm + exit_comm

        # 3. Net PnL
        net_pnl = gross_pnl - total_comm

        return {
            "gross_pnl": round(gross_pnl, 2),
            "entry_commission": round(entry_comm, 2),
            "exit_commission": round(exit_comm, 2),
            "total_commission": round(total_comm, 2),
            "net_pnl": round(net_pnl, 2),
        }


__all__ = [
    "AbstractCommissionModel",
    "FixedCommissionModel",
    "FixedPerShareCommissionModel",
    "PercentageCommissionModel",
    "PerLotCommissionModel",
    "BrokerSpecificCommissionModel",
    "MakerTakerCommissionModel",
    "CommissionEngine",
]
