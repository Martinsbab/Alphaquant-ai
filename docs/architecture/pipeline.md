# 🏛️ 8-Stage Institutional Backtesting Architecture

## Paradigm Shift

### Legacy Naive Model
```
Signal → Buy → Profit
```
*Problems with the naive paradigm:*
- Assumes instant execution at signal generation price (ignores latency).
- Ignores position sizing, portfolio constraints, and pre-trade risk controls.
- Ignores market friction (slippage, market impact, order book depth, bid-ask spread).
- Ignores broker mechanics (commissions, borrowing fees, margin requirements, order lifecycle).
- Over-simplifies performance metrics, leading to backtest overfitting and real-world failure.

---

### Institutional 8-Stage Architecture Pipeline
```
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
```

---

## Detailed Pipeline Stage Breakdown

### 1. Market Data (`Stage1MarketDataEngine`)
- **Responsibility**: Ingestion, alignment, tick/bar aggregation, and historical lookback buffer management.
- **Inputs**: Multi-asset OHLCV bars, tick data, order book quotes, fundamental data, alternative data feeds.
- **Outputs**: Synchronized `MarketDataBar` objects per timestamp across symbols.

### 2. Strategy (`Stage2StrategyEngine`)
- **Responsibility**: Alpha hypothesis evaluation, feature processing, indicator calculation, and directional signal emission.
- **Inputs**: Current `MarketDataBar` and historical price/feature DataFrames.
- **Outputs**: Raw `Signal` entities (`LONG`, `SHORT`, `FLAT`, confidence score, target allocation weight).
- **Invariants**: Absolutely zero knowledge of available capital, existing positions, or execution friction.

### 3. Risk Engine (`Stage3RiskEngine`)
- **Responsibility**: Pre-trade risk validation, position cap enforcement, drawdown protection, and Stop-Loss / Take-Profit trigger monitoring.
- **Inputs**: Raw `Signal`, current `BacktestPortfolio` state, current prices.
- **Outputs**: Approved/vetoed signal boolean and optional position scale factor.

### 4. Order Generation (`Stage4OrderGeneration`)
- **Responsibility**: Translating risk-approved signals into structured order specifications using position sizing models.
- **Inputs**: Approved `Signal`, portfolio equity, volatility metrics, risk-per-trade parameters.
- **Outputs**: Actionable `Order` entities (Order Type: Market, Limit, Stop; Quantity; Time-In-Force).

### 5. Execution Simulator (`Stage5ExecutionSimulator`)
- **Responsibility**: Microstructure simulation modeling slippage, market impact, liquidity limits, and latency.
- **Inputs**: Proposed `Order` and current bar price/volume parameters (`open`, `high`, `low`, `close`, `volume`).
- **Outputs**: Realistic fill price, filled quantity, and slippage metrics.

### 6. Broker Simulator (`Stage6BrokerSimulator`)
- **Responsibility**: Broker/exchange lifecycle simulation, fee schedules, margin requirements, and trade fill event generation.
- **Inputs**: Order fill parameters from Execution Simulator.
- **Outputs**: Executed `Trade` entities, commission ledger updates, and order status transitions (`FILLED`, `PARTIALLY_FILLED`, `REJECTED`).

### 7. Portfolio (`Stage7PortfolioTracker`)
- **Responsibility**: Multi-asset portfolio state tracking, cash balance accounting, average cost basis management, realized/unrealized PnL, and mark-to-market equity curve calculation.
- **Inputs**: Executed `Trade` entities and market price ticks.
- **Outputs**: Updated position balances and continuous equity time-series.

### 8. Performance Analytics (`Stage8PerformanceAnalytics`)
- **Responsibility**: Quantitative statistics evaluation, tear-sheet report generation, and stochastic stress testing.
- **Inputs**: Portfolio equity time-series and full transacted trade logs.
- **Outputs**: Institutional metrics (`CAGR`, `Sharpe Ratio`, `Sortino Ratio`, `Calmar Ratio`, `Max Drawdown`, `Win Rate`, `Profit Factor`, `Expectancy`, `Alpha/Beta`) and tear-sheet research reports.

---

## Code Example

```python
from alphaquant.backtesting import InstitutionalBacktestPipeline, Stage2StrategyEngine
from alphaquant.shared.kernel.types import SignalDirection

# Define custom strategy alpha logic
def momentum_alpha(symbol, current_bar, history):
    if len(history) >= 20:
        sma = history["close"].tail(20).mean()
        if float(current_bar.close) > sma:
            return SignalDirection.LONG
    return SignalDirection.FLAT

strategy = Stage2StrategyEngine(strategy_id="momentum_v1", signal_fn=momentum_alpha)
pipeline = InstitutionalBacktestPipeline(initial_capital=Decimal("100000.00"))

# Run full 8-stage backtest
metrics, report_md = pipeline.run(data=market_data, strategy=strategy)
print(report_md)
```
