"""
AlphaQuant AI - Market Data & Backtest Declarative Models

SQLAlchemy 2.x declarative models for quantitative market data, technical indicators,
market structure events, feature datasets, trades, and backtest results.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from decimal import Decimal
from typing import Any, List, Optional

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship, validates

from alphaquant.infrastructure.persistence.database.base import BaseModel


class MarketCandle(BaseModel):
    """
    OHLCV Candlestick model for historical and real-time market data across timeframes.

    Stores primary price bar data including open, high, low, close, volume, and VWAP.
    Enforces strict physical price bounds via database-level check constraints and ORM validators.
    """

    __tablename__ = "market_candles"

    symbol: Mapped[str] = mapped_column(String(20), nullable=False, index=True, comment="Ticker symbol")
    exchange: Mapped[str] = mapped_column(String(50), default="NASDAQ", nullable=False, comment="Exchange identifier")
    interval: Mapped[str] = mapped_column(String(10), default="1d", nullable=False, index=True, comment="Candle interval (e.g. 1m, 1h, 1d)")
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True, comment="Candle open timestamp (UTC)")
    open: Mapped[Decimal] = mapped_column(Numeric(20, 8), nullable=False, comment="Open price")
    high: Mapped[Decimal] = mapped_column(Numeric(20, 8), nullable=False, comment="High price")
    low: Mapped[Decimal] = mapped_column(Numeric(20, 8), nullable=False, comment="Low price")
    close: Mapped[Decimal] = mapped_column(Numeric(20, 8), nullable=False, comment="Close price")
    volume: Mapped[Decimal] = mapped_column(Numeric(20, 4), nullable=False, comment="Base asset trading volume")
    quote_volume: Mapped[Decimal] = mapped_column(Numeric(20, 4), default=Decimal("0.0"), nullable=False, comment="Quote asset trading volume")
    vwap: Mapped[Optional[Decimal]] = mapped_column(Numeric(20, 8), nullable=True, comment="Volume weighted average price")
    trades_count: Mapped[Optional[int]] = mapped_column(Integer, nullable=True, comment="Total number of trades in candle")
    is_final: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False, comment="Flag indicating if candle is closed")

    # Relationships
    indicators: Mapped[List[TechnicalIndicator]] = relationship("TechnicalIndicator", back_populates="candle", cascade="all, delete-orphan")
    structures: Mapped[List[MarketStructure]] = relationship("MarketStructure", back_populates="candle", cascade="all, delete-orphan")

    __table_args__ = (
        UniqueConstraint("symbol", "interval", "timestamp", name="uq_candle_symbol_interval_time"),
        Index("ix_candle_lookup", "symbol", "interval", "timestamp"),
        CheckConstraint("open > 0 AND high > 0 AND low > 0 AND close > 0", name="chk_candle_prices_positive"),
        CheckConstraint("high >= low", name="chk_candle_high_gte_low"),
        CheckConstraint("high >= open AND high >= close", name="chk_candle_high_max"),
        CheckConstraint("low <= open AND low <= close", name="chk_candle_low_min"),
        CheckConstraint("volume >= 0 AND quote_volume >= 0", name="chk_candle_volume_positive"),
    )

    @validates("open", "high", "low", "close", "volume")
    def validate_positive_prices(self, key: str, value: Any) -> Decimal:
        """Validate that numeric price and volume inputs are positive."""
        if value is None:
            raise ValueError(f"Attribute '{key}' cannot be None")
        val = Decimal(str(value))
        if key == "volume":
            if val < Decimal("0"):
                raise ValueError(f"Volume cannot be negative: {val}")
        else:
            if val <= Decimal("0"):
                raise ValueError(f"Price attribute '{key}' must be strictly positive: {val}")
        return val


class TechnicalIndicator(BaseModel):
    """
    Technical Indicator model for computed quantitative indicators (SMA, EMA, RSI, MACD, Bollinger Bands).

    Linked to specific market candles with support for primary, secondary (signal), and tertiary (histogram) values.
    """

    __tablename__ = "technical_indicators"

    candle_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("market_candles.id", ondelete="CASCADE"), nullable=True)
    symbol: Mapped[str] = mapped_column(String(20), nullable=False, index=True, comment="Ticker symbol")
    interval: Mapped[str] = mapped_column(String(10), default="1d", nullable=False, comment="Bar timeframe")
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True, comment="Indicator timestamp (UTC)")
    indicator_name: Mapped[str] = mapped_column(String(50), nullable=False, index=True, comment="Indicator name (e.g. RSI_14, MACD_12_26_9)")
    value: Mapped[Decimal] = mapped_column(Numeric(20, 8), nullable=False, comment="Primary indicator value")
    secondary_value: Mapped[Optional[Decimal]] = mapped_column(Numeric(20, 8), nullable=True, comment="Secondary value (e.g. MACD signal, upper band)")
    tertiary_value: Mapped[Optional[Decimal]] = mapped_column(Numeric(20, 8), nullable=True, comment="Tertiary value (e.g. MACD histogram, lower band)")
    parameters_json: Mapped[Optional[str]] = mapped_column(Text, default="{}", nullable=True, comment="JSON parameters used for calculation")

    # Relationship
    candle: Mapped[Optional[MarketCandle]] = relationship("MarketCandle", back_populates="indicators")

    __table_args__ = (
        UniqueConstraint("symbol", "interval", "indicator_name", "timestamp", name="uq_indicator_symbol_time"),
        Index("ix_indicator_lookup", "symbol", "indicator_name", "timestamp"),
    )

    @property
    def parameters(self) -> dict[str, Any]:
        """Parse parameters JSON into dictionary."""
        if self.parameters_json:
            return json.loads(self.parameters_json)
        return {}

    @parameters.setter
    def parameters(self, val: dict[str, Any]) -> None:
        """Serialize parameters dictionary to JSON."""
        self.parameters_json = json.dumps(val)


class MarketStructure(BaseModel):
    """
    Market Structure event model tracking price action structural events.

    Identifies Order Blocks, Fair Value Gaps (FVG), Swing Highs/Lows, and Liquidity Sweeps.
    """

    __tablename__ = "market_structures"

    candle_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("market_candles.id", ondelete="CASCADE"), nullable=True)
    symbol: Mapped[str] = mapped_column(String(20), nullable=False, index=True, comment="Ticker symbol")
    interval: Mapped[str] = mapped_column(String(10), default="1d", nullable=False, comment="Bar timeframe")
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True, comment="Structure detection timestamp")
    structure_type: Mapped[str] = mapped_column(String(50), nullable=False, index=True, comment="Type (e.g. SWING_HIGH, ORDER_BLOCK_BULL, FVG_BEAR)")
    price_level: Mapped[Decimal] = mapped_column(Numeric(20, 8), nullable=False, comment="Primary price level of structure")
    upper_bound: Mapped[Optional[Decimal]] = mapped_column(Numeric(20, 8), nullable=True, comment="Upper boundary for zone-based structures")
    lower_bound: Mapped[Optional[Decimal]] = mapped_column(Numeric(20, 8), nullable=True, comment="Lower boundary for zone-based structures")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False, index=True, comment="Active/unmitigated status flag")
    metadata_json: Mapped[Optional[str]] = mapped_column(Text, default="{}", nullable=True, comment="Custom structural metadata")

    # Relationship
    candle: Mapped[Optional[MarketCandle]] = relationship("MarketCandle", back_populates="structures")

    __table_args__ = (
        Index("ix_structure_lookup", "symbol", "structure_type", "is_active", "timestamp"),
        CheckConstraint("upper_bound IS NULL OR lower_bound IS NULL OR upper_bound >= lower_bound", name="chk_structure_bounds"),
    )


class FeatureDataset(BaseModel):
    """
    Feature Dataset model storing engineered feature matrices for Machine Learning models and strategy backtesting.

    Contains feature definitions, row/col matrix metadata, and versioning.
    """

    __tablename__ = "feature_datasets"

    name: Mapped[str] = mapped_column(String(100), nullable=False, index=True, comment="Dataset name")
    symbol: Mapped[str] = mapped_column(String(20), nullable=False, index=True, comment="Ticker symbol")
    timeframe: Mapped[str] = mapped_column(String(10), default="1d", nullable=False, comment="Bar timeframe")
    start_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, comment="Start window timestamp")
    end_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, comment="End window timestamp")
    rows_count: Mapped[int] = mapped_column(Integer, nullable=False, comment="Total feature rows")
    cols_count: Mapped[int] = mapped_column(Integer, nullable=False, comment="Total feature columns")
    version: Mapped[str] = mapped_column(String(20), default="1.0.0", nullable=False, comment="Dataset version")
    feature_names_json: Mapped[str] = mapped_column(Text, nullable=False, comment="List of feature column names as JSON")
    feature_matrix_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True, comment="Serialized feature matrix payload")

    # Relationships
    backtest_results: Mapped[List[BacktestResult]] = relationship("BacktestResult", back_populates="feature_dataset")

    __table_args__ = (
        UniqueConstraint("name", "symbol", "version", "start_time", "end_time", name="uq_feature_dataset_identity"),
        Index("ix_feature_dataset_lookup", "name", "symbol", "version"),
        CheckConstraint("rows_count >= 0 AND cols_count >= 0", name="chk_dataset_counts_positive"),
    )

    @property
    def feature_names(self) -> list[str]:
        """Get parsed list of feature column names."""
        return json.loads(self.feature_names_json) if self.feature_names_json else []

    @feature_names.setter
    def feature_names(self, val: list[str]) -> None:
        """Set feature column names as JSON string."""
        self.feature_names_json = json.dumps(val)


class BacktestResult(BaseModel):
    """
    Backtest Result model storing performance metrics, equity curves, and trade statistics from strategy simulations.

    Linked to Strategy and optional FeatureDataset.
    """

    __tablename__ = "backtest_results"

    strategy_id: Mapped[str] = mapped_column(String(36), ForeignKey("strategies.id", ondelete="CASCADE"), nullable=False)
    feature_dataset_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("feature_datasets.id", ondelete="SET NULL"), nullable=True)
    run_name: Mapped[str] = mapped_column(String(100), nullable=False, index=True, comment="Run identifier name")
    start_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, comment="Simulation start timestamp")
    end_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, comment="Simulation end timestamp")
    initial_capital: Mapped[Decimal] = mapped_column(Numeric(20, 8), nullable=False, comment="Starting capital")
    final_equity: Mapped[Decimal] = mapped_column(Numeric(20, 8), nullable=False, comment="Ending capital")
    total_return: Mapped[Decimal] = mapped_column(Numeric(20, 8), nullable=False, comment="Total percentage return decimal")
    cagr: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 6), nullable=True, comment="Compound Annual Growth Rate")
    sharpe_ratio: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 6), nullable=True, comment="Annualized Sharpe Ratio")
    sortino_ratio: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 6), nullable=True, comment="Annualized Sortino Ratio")
    max_drawdown: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 6), nullable=True, comment="Maximum Drawdown decimal")
    win_rate: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 6), nullable=True, comment="Win rate ratio (0.0 to 1.0)")
    profit_factor: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 6), nullable=True, comment="Gross profits divided by gross losses")
    total_trades: Mapped[int] = mapped_column(Integer, default=0, nullable=False, comment="Total executed trades in simulation")
    equity_curve_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True, comment="Serialized equity curve time series")
    drawdown_series_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True, comment="Serialized drawdown time series")
    metrics_json: Mapped[Optional[str]] = mapped_column(Text, default="{}", nullable=True, comment="Detailed performance metrics dictionary")

    # Relationships
    strategy: Mapped[Any] = relationship("Strategy", back_populates="backtest_results")
    feature_dataset: Mapped[Optional[FeatureDataset]] = relationship("FeatureDataset", back_populates="backtest_results")

    __table_args__ = (
        Index("ix_backtest_strategy_run", "strategy_id", "run_name", "start_date"),
        CheckConstraint("initial_capital > 0", name="chk_backtest_initial_capital_positive"),
        CheckConstraint("total_trades >= 0", name="chk_backtest_total_trades_positive"),
    )


__all__ = [
    "MarketCandle",
    "TechnicalIndicator",
    "MarketStructure",
    "FeatureDataset",
    "BacktestResult",
]
