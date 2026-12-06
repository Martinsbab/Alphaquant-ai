"""
AlphaQuant AI - Institutional 8-Stage Backtesting Pipeline

Transforms the naive 'Signal → Buy → Profit' flow into an institutional-grade 8-stage backtesting pipeline:

Market Data
    ↓
Strategy
    ↓
Risk Engine
    ↓
Order Generation
    ↓
Execution Simulator
    ↓
Broker Simulator
    ↓
Portfolio
    ↓
Performance Analytics
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from typing import Any, Callable, Dict, List, Optional, Tuple
import logging
import pandas as pd

from alphaquant.domain.entities.order import Order
from alphaquant.domain.entities.position import Position
from alphaquant.domain.entities.signal import Signal
from alphaquant.domain.entities.trade import Trade
from alphaquant.domain.services.backtesting.execution_simulator import ExecutionSimulator
from alphaquant.domain.services.backtesting.order_manager import BacktestOrderManager
from alphaquant.domain.services.backtesting.performance_metrics import BacktestMetrics, PerformanceEvaluator
from alphaquant.domain.services.backtesting.portfolio import BacktestPortfolio
from alphaquant.domain.services.backtesting.position_sizer import PositionSizer, SizingModel
from alphaquant.domain.services.backtesting.reports import BacktestReporter
from alphaquant.domain.services.backtesting.risk_manager import BacktestRiskManager
from alphaquant.shared.kernel.types import (
    Currency,
    Money,
    OrderSide,
    OrderStatus,
    OrderType,
    SignalDirection,
    SignalId,
    SignalStrength,
    SignalType,
    StrategyId,
    Symbol,
    Timestamp,
    now_utc,
)
from alphaquant.shared.kernel.utils import generate_id

logger = logging.getLogger(__name__)


# ============================================================================
# STAGE 1: MARKET DATA
# ============================================================================

@dataclass
class MarketDataBar:
    """Represents a synchronized market data bar for a symbol."""
    timestamp: datetime
    symbol: str
    open: Decimal
    high: Decimal
    low: Decimal
    close: Decimal
    volume: Decimal


class Stage1MarketDataEngine:
    """
    Stage 1: Market Data Engine.
    
    Ingests time-series market data, handles tick/bar aggregation,
    and feeds synchronized price bars into the strategy engine.
    """

    def __init__(self, data: Dict[str, pd.DataFrame]) -> None:
        """
        Initialize with data dict mapping ticker symbol -> pandas DataFrame
        with columns: ['open', 'high', 'low', 'close', 'volume'].
        """
        self.data = data
        self._timestamps: List[datetime] = []
        self._build_timestamp_index()

    def _build_timestamp_index(self) -> None:
        ts_set = set()
        for df in self.data.values():
            if isinstance(df.index, pd.DatetimeIndex):
                ts_set.update(df.index.to_pydatetime())
        self._timestamps = sorted(list(ts_set))

    @property
    def timestamps(self) -> List[datetime]:
        return self._timestamps

    def get_bar(self, symbol: str, timestamp: datetime) -> Optional[MarketDataBar]:
        df = self.data.get(symbol)
        if df is None or timestamp not in df.index:
            return None
        row = df.loc[timestamp]
        return MarketDataBar(
            timestamp=timestamp,
            symbol=symbol,
            open=Decimal(str(row["open"])),
            high=Decimal(str(row["high"])),
            low=Decimal(str(row["low"])),
            close=Decimal(str(row["close"])),
            volume=Decimal(str(row.get("volume", 0))),
        )


# ============================================================================
# STAGE 2: STRATEGY
# ============================================================================

class Stage2StrategyEngine:
    """
    Stage 2: Strategy Alpha Engine.
    
    Formulates alpha hypotheses and generates raw directional signals.
    Zero awareness of portfolio state, cash limits, or execution costs.
    """

    def __init__(
        self,
        strategy_id: str,
        signal_fn: Optional[Callable[[str, MarketDataBar, pd.DataFrame], Optional[SignalDirection]]] = None,
    ) -> None:
        self.strategy_id = StrategyId(generate_id()) if not strategy_id else StrategyId(strategy_id)
        self.signal_fn = signal_fn

    def generate_signal(
        self,
        symbol: str,
        current_bar: MarketDataBar,
        history: pd.DataFrame,
    ) -> Optional[Signal]:
        """Generate raw signal based on market data bar and historical bars."""
        if self.signal_fn:
            direction = self.signal_fn(symbol, current_bar, history)
            if direction is None or direction == SignalDirection.FLAT:
                return None
            return Signal(
                strategy_id=self.strategy_id,
                symbol=Symbol(symbol),
                direction=direction,
                strength=SignalStrength.STRONG,
                price=current_bar.close,
                timestamp=Timestamp(current_bar.timestamp),
            )
        return None


# ============================================================================
# STAGE 3: RISK ENGINE
# ============================================================================

class Stage3RiskEngine:
    """
    Stage 3: Pre-Trade Risk Engine.
    
    Validates strategy signals against portfolio constraints, maximum drawdowns,
    position concentration caps, leverage limits, and active Stop-Loss/Take-Profit triggers.
    """

    def __init__(
        self,
        max_position_pct: Decimal = Decimal("0.20"),
        max_portfolio_drawdown: Decimal = Decimal("0.15"),
        stop_loss_pct: Decimal = Decimal("0.05"),
        take_profit_pct: Decimal = Decimal("0.10"),
    ) -> None:
        self.domain_risk_manager = BacktestRiskManager(
            max_position_pct=max_position_pct,
            max_drawdown_pct=max_portfolio_drawdown,
            stop_loss_pct=stop_loss_pct,
            take_profit_pct=take_profit_pct,
        )

    def validate_signal(
        self,
        signal: Signal,
        portfolio: BacktestPortfolio,
        current_price: Decimal,
    ) -> bool:
        """Validate if the signal passes risk constraints."""
        if signal.direction == SignalDirection.FLAT:
            return False

        # Create temporary order to validate pre-trade risk constraints
        side = OrderSide.BUY if signal.direction == SignalDirection.LONG else OrderSide.SELL
        temp_order = Order(
            portfolio_id="backtest_portfolio",
            symbol=str(signal.symbol),
            side=side,
            order_type=OrderType.MARKET,
            quantity=Decimal("1"),
            price=current_price,
        )
        is_allowed, reason = self.domain_risk_manager.validate_order(
            order=temp_order,
            portfolio=portfolio,
        )
        if not is_allowed:
            logger.debug(f"Risk Engine rejected signal for {signal.symbol}: {reason}")
        return is_allowed

    def check_position_exit(
        self,
        portfolio: BacktestPortfolio,
        current_bar: MarketDataBar,
    ) -> List[Tuple[str, OrderSide, Decimal, str]]:
        """Check active positions for Stop Loss or Take Profit breaches."""
        return self.domain_risk_manager.check_stop_triggers(
            portfolio=portfolio,
            current_prices={current_bar.symbol: current_bar.close},
        )


# ============================================================================
# STAGE 4: ORDER GENERATION
# ============================================================================

class Stage4OrderGeneration:
    """
    Stage 4: Order Generation Engine.
    
    Transforms approved signals and risk parameters into structured Order entities
    using position sizing models (Equal Weight, Volatility Adjusted, Kelly Criterion).
    """

    def __init__(
        self,
        sizing_model: SizingModel = SizingModel.FIXED_PERCENT,
        risk_per_trade: Decimal = Decimal("0.10"),
    ) -> None:
        self.position_sizer = PositionSizer(
            model=sizing_model,
            pct_allocation=risk_per_trade,
        )
        self.order_manager = BacktestOrderManager()

    def generate_order(
        self,
        signal: Signal,
        portfolio: BacktestPortfolio,
        current_price: Decimal,
        volatility: Optional[Decimal] = None,
    ) -> Optional[Order]:
        """Convert a risk-approved signal into an Order."""
        equity = portfolio.calculate_total_equity()
        # Calculate target position size
        target_qty = self.position_sizer.calculate_quantity(
            price=current_price,
            equity=equity,
            atr=volatility,
        )

        if target_qty <= Decimal("0"):
            return None

        side = OrderSide.BUY if signal.direction == SignalDirection.LONG else OrderSide.SELL
        order = self.order_manager.create_order(
            symbol=str(signal.symbol),
            side=side,
            order_type=OrderType.MARKET,
            quantity=target_qty,
            price=current_price,
        )
        return order


# ============================================================================
# STAGE 5: EXECUTION SIMULATOR
# ============================================================================

class Stage5ExecutionSimulator:
    """
    Stage 5: Execution Simulator.
    
    Simulates market micro-structure friction including slippage models,
    market impact, and bid-ask spread costs.
    """

    def __init__(
        self,
        slippage_pct: Decimal = Decimal("0.0005"),
        commission_rate: Decimal = Decimal("0.0005"),
        min_commission: Decimal = Decimal("1.00"),
    ) -> None:
        self.sim = ExecutionSimulator(
            slippage_pct=slippage_pct,
            commission_rate=commission_rate,
            min_commission=min_commission,
        )

    def simulate_execution(
        self,
        order: Order,
        current_bar: MarketDataBar,
    ) -> Optional[Tuple[Decimal, Decimal, Decimal]]:
        """
        Simulate order fill against current bar liquidity.
        
        Returns:
            Tuple of (fill_price, fill_quantity, commission) or None if unfilled.
        """
        bar_dict = {
            "open": current_bar.open,
            "high": current_bar.high,
            "low": current_bar.low,
            "close": current_bar.close,
            "volume": current_bar.volume,
        }
        return self.sim.execute_order(
            order=order,
            current_bar=bar_dict,
            timestamp=current_bar.timestamp,
        )


# ============================================================================
# STAGE 6: BROKER SIMULATOR
# ============================================================================

class Stage6BrokerSimulator:
    """
    Stage 6: Broker & Exchange Simulator.
    
    Simulates broker order management lifecycle, commission ledgering,
    margin verification, and Trade fill event generation.
    """

    def __init__(self) -> None:
        self.trades: List[Trade] = []

    def process_fill(
        self,
        order: Order,
        fill_price: Decimal,
        fill_qty: Decimal,
        commission: Decimal,
        timestamp: datetime,
    ) -> Trade:
        """Process order fill into a completed Trade entity and update order status."""
        order.status = OrderStatus.FILLED
        order.filled_quantity = fill_qty

        trade = Trade(
            order_id=order.id,
            portfolio_id=order.portfolio_id,
            symbol=order.symbol,
            side=order.side,
            quantity=fill_qty,
            price=fill_price,
            commission=Money(amount=commission, currency=Currency("USD")),
            executed_at=Timestamp(timestamp),
        )
        self.trades.append(trade)
        return trade


# ============================================================================
# STAGE 7: PORTFOLIO
# ============================================================================

class Stage7PortfolioTracker:
    """
    Stage 7: Portfolio State & Accounting Engine.
    
    Tracks cash balance, active holdings, average entry cost bases,
    unrealized/realized PnL, and total equity curve over time.
    """

    def __init__(self, initial_capital: Decimal = Decimal("100000.00"), currency: str = "USD") -> None:
        self.portfolio = BacktestPortfolio(initial_capital=initial_capital, currency=currency)

    def process_trade(self, trade: Trade) -> Position:
        """Update portfolio state upon trade execution."""
        side_str = "BUY" if trade.side == OrderSide.BUY else "SELL"
        comm_val = trade.commission.amount if isinstance(trade.commission, Money) else trade.commission
        # Deduct commission from cash
        self.portfolio.cash_balance -= comm_val

        return self.portfolio.update_position(
            symbol=str(trade.symbol),
            quantity_delta=trade.quantity,
            fill_price=trade.price,
            side=side_str,
        )

    def mark_to_market(self, timestamp: datetime, current_prices: Dict[str, Decimal]) -> Decimal:
        """Update positions with latest market prices and record equity curve checkpoint."""
        self.portfolio.update_market_prices(current_prices)
        return self.portfolio.record_equity(timestamp)


# ============================================================================
# STAGE 8: PERFORMANCE ANALYTICS
# ============================================================================

class Stage8PerformanceAnalytics:
    """
    Stage 8: Performance Analytics & Reporting.
    
    Calculates quantitative performance statistics (CAGR, Sharpe, Sortino,
    Calmar, Max Drawdown, Win Rate, Profit Factor, Expectancy) and generates reports.
    """

    def __init__(self, risk_free_rate: float = 0.02, periods_per_year: int = 252) -> None:
        self.evaluator = PerformanceEvaluator(
            risk_free_rate=risk_free_rate,
            periods_per_year=periods_per_year,
        )
        self.reporter = BacktestReporter()

    def evaluate(
        self,
        equity_series: pd.Series,
        trades: List[Trade],
        initial_capital: Decimal = Decimal("100000.00"),
    ) -> BacktestMetrics:
        """Calculate complete performance statistics."""
        return self.evaluator.evaluate(
            equity_series=equity_series,
            trades=trades,
            initial_capital=initial_capital,
        )

    def generate_report(self, metrics: BacktestMetrics, run_name: str = "AlphaQuant AI - Backtest Performance Report") -> str:
        """Generate human-readable Markdown tear-sheet report."""
        return self.reporter.generate_markdown_report(run_name=run_name, metrics=metrics)


# ============================================================================
# MASTER ORCHESTRATOR: INSTITUTIONAL BACKTEST PIPELINE
# ============================================================================

class InstitutionalBacktestPipeline:
    """
    Master orchestrator running the full 8-Stage Institutional Backtesting Architecture:
    
    1. Market Data → 2. Strategy → 3. Risk Engine → 4. Order Generation → 
    5. Execution Simulator → 6. Broker Simulator → 7. Portfolio → 8. Performance Analytics
    """

    def __init__(
        self,
        initial_capital: Decimal = Decimal("100000.00"),
        slippage_pct: Decimal = Decimal("0.0005"),
        commission_rate: Decimal = Decimal("0.0005"),
        max_position_pct: Decimal = Decimal("0.20"),
        risk_free_rate: float = 0.02,
    ) -> None:
        self.initial_capital = initial_capital

        # Initialize the 8 stages
        self.stage3_risk = Stage3RiskEngine(max_position_pct=max_position_pct)
        self.stage4_order_gen = Stage4OrderGeneration()
        self.stage5_exec_sim = Stage5ExecutionSimulator(
            slippage_pct=slippage_pct,
            commission_rate=commission_rate,
        )
        self.stage6_broker = Stage6BrokerSimulator()
        self.stage7_portfolio = Stage7PortfolioTracker(initial_capital=initial_capital)
        self.stage8_analytics = Stage8PerformanceAnalytics(risk_free_rate=risk_free_rate)

    def run(
        self,
        data: Dict[str, pd.DataFrame],
        strategy: Stage2StrategyEngine,
    ) -> Tuple[BacktestMetrics, str]:
        """
        Execute the 8-stage backtesting pipeline across market data.
        
        Args:
            data: Ticker -> DataFrame mapping with Market Data.
            strategy: Stage2StrategyEngine instance.
            
        Returns:
            Tuple of (BacktestMetrics, report_markdown_string).
        """
        # Stage 1: Market Data Initialization
        stage1_data = Stage1MarketDataEngine(data)
        symbols = list(data.keys())

        logger.info(f"Starting 8-Stage Backtest across {len(symbols)} symbols over {len(stage1_data.timestamps)} timestamps")

        for ts in stage1_data.timestamps:
            current_prices: Dict[str, Decimal] = {}

            for symbol in symbols:
                bar = stage1_data.get_bar(symbol, ts)
                if bar is None:
                    continue

                current_prices[symbol] = bar.close
                history_df = data[symbol].loc[:ts]

                # Check pre-trade stop loss / take profit rules (Stage 3)
                exits = self.stage3_risk.check_position_exit(
                    portfolio=self.stage7_portfolio.portfolio,
                    current_bar=bar,
                )
                for sym, exit_side, exit_qty, exit_reason in exits:
                    pos = self.stage7_portfolio.portfolio.get_position(sym)
                    if pos and pos.quantity > Decimal("0"):
                        exit_order = self.stage4_order_gen.order_manager.create_order(
                            symbol=sym,
                            side=exit_side,
                            order_type=OrderType.MARKET,
                            quantity=exit_qty,
                            price=bar.close,
                        )
                        fill_res = self.stage5_exec_sim.simulate_execution(exit_order, bar)
                        if fill_res:
                            fp, fq, comm = fill_res
                            trade = self.stage6_broker.process_fill(exit_order, fp, fq, comm, ts)
                            self.stage7_portfolio.process_trade(trade)

                # Stage 2: Strategy Alpha Generation
                raw_signal = strategy.generate_signal(symbol, bar, history_df)
                if raw_signal is None:
                    continue

                # Stage 3: Risk Engine Pre-Trade Filter
                is_valid = self.stage3_risk.validate_signal(
                    signal=raw_signal,
                    portfolio=self.stage7_portfolio.portfolio,
                    current_price=bar.close,
                )
                if not is_valid:
                    continue

                # Stage 4: Order Generation
                order = self.stage4_order_gen.generate_order(
                    signal=raw_signal,
                    portfolio=self.stage7_portfolio.portfolio,
                    current_price=bar.close,
                )
                if order is None:
                    continue

                # Stage 5: Execution Simulator
                fill_result = self.stage5_exec_sim.simulate_execution(order, bar)
                if fill_result is None:
                    continue

                fill_price, fill_qty, commission = fill_result

                # Stage 6: Broker Simulator
                trade = self.stage6_broker.process_fill(
                    order=order,
                    fill_price=fill_price,
                    fill_qty=fill_qty,
                    commission=commission,
                    timestamp=ts,
                )

                # Stage 7: Portfolio State Update
                self.stage7_portfolio.process_trade(trade)

            # Stage 7 (cont): End-of-bar Mark to Market Valuation
            if current_prices:
                self.stage7_portfolio.mark_to_market(ts, current_prices)

        # Stage 8: Performance Analytics Evaluation
        eq_series = self.stage7_portfolio.portfolio.get_equity_series()
        metrics = self.stage8_analytics.evaluate(
            equity_series=eq_series,
            trades=self.stage6_broker.trades,
            initial_capital=self.initial_capital,
        )
        report = self.stage8_analytics.generate_report(metrics)

        return metrics, report
