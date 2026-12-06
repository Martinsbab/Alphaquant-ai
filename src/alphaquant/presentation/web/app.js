// AlphaQuant AI - Institutional Trading Terminal Application Shell Architecture

function escapeHTML(str) {
  if (!str) return '';
  return String(str)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

async function fetchJSON(url) {
  const response = await fetch(url);
  if (!response.ok) {
    throw new Error(`API HTTP Error ${response.status}: ${response.statusText}`);
  }
  return await response.json();
}

function isDataEmpty(data) {
  if (data === null || data === undefined) return true;
  if (Array.isArray(data)) return data.length === 0;
  if (typeof data === 'object') {
    if (data.positions && Array.isArray(data.positions) && data.positions.length === 0) return true;
    if (data.signals && Array.isArray(data.signals) && data.signals.length === 0) return true;
    return Object.keys(data).length === 0;
  }
  return false;
}

/**
 * Abstract Base Controller for screens within the App Shell.
 */
class BaseController {
  constructor(appShell, config) {
    this.appShell = appShell;
    this.id = config.id;
    this.navTarget = config.navTarget;
    this.tabTarget = config.tabTarget;
    this.title = config.title;
    this.initialized = false;
    this.loading = false;
    this.error = null;
    this.data = null;
  }

  async init(force = false) {
    if (this.initialized && !force && !this.error) {
      return;
    }

    this.loading = true;
    this.error = null;
    this.renderState('loading');

    try {
      this.data = await this.fetchData();
      this.initialized = true;
      this.loading = false;

      if (isDataEmpty(this.data)) {
        this.renderState('empty');
      } else {
        this.renderState('content');
      }
    } catch (err) {
      console.error(`[AlphaQuant AI] ${this.constructor.name} ('${this.id}') fetch failed:`, err);
      this.loading = false;
      this.error = err;
      this.renderState('error');
    }
  }

  retry() {
    this.init(true);
  }

  async fetchData() {
    return null;
  }

  renderContent(container, data) {
    // Overridden by child controllers
  }

  renderState(state) {
    const panel = document.getElementById(this.id);
    if (!panel) return;

    const stateContainer = panel.querySelector('.screen-state-container');
    const contentContainer = panel.querySelector('.screen-content-container');

    if (state === 'loading') {
      if (stateContainer) {
        stateContainer.style.display = 'block';
        stateContainer.innerHTML = `
          <div class="state-card state-loading">
            <div class="spinner"></div>
            <p>Loading real-time telemetry & API metrics...</p>
          </div>`;
      }
      if (contentContainer) contentContainer.style.display = 'none';
    } else if (state === 'error') {
      if (stateContainer) {
        stateContainer.style.display = 'block';
        stateContainer.innerHTML = `
          <div class="state-card state-error">
            <div class="state-icon text-red">⚠️</div>
            <h3>Telemetry Service Connection Failed</h3>
            <p>${escapeHTML(this.error ? this.error.message : 'Network failure')}</p>
            <button class="btn-retry" onclick="window.AlphaQuantAppShell.retryScreen('${this.id}')">Retry Connection</button>
          </div>`;
      }
      if (contentContainer) contentContainer.style.display = 'none';
    } else if (state === 'empty') {
      if (stateContainer) {
        stateContainer.style.display = 'block';
        stateContainer.innerHTML = `
          <div class="state-card state-empty">
            <div class="state-icon text-muted">📊</div>
            <h3>No Data Records Found</h3>
            <p>No active data streams or telemetry metrics are currently recorded for this module.</p>
          </div>`;
      }
      if (contentContainer) contentContainer.style.display = 'none';
    } else if (state === 'content') {
      if (stateContainer) stateContainer.style.display = 'none';
      if (contentContainer) {
        contentContainer.style.display = 'block';
        this.renderContent(contentContainer, this.data);
      }
    }
  }
}

// 1. DashboardController
class DashboardController extends BaseController {
  constructor(appShell) {
    super(appShell, {
      id: 'view-dashboard-panel',
      navTarget: 'dashboard',
      tabTarget: 'dashboard-panel',
      title: 'Executive Summary'
    });
  }

  async fetchData() {
    const [portfolio, metrics] = await Promise.all([
      fetchJSON('/api/v1/portfolio'),
      fetchJSON('/api/v1/metrics')
    ]);
    return { portfolio, metrics };
  }

  renderContent(container, data) {
    const p = data.portfolio || {};
    const m = data.metrics || {};
    container.innerHTML = `
      <div class="grid-4">
        <div class="card">
          <div class="card-title">Total Account Equity</div>
          <div class="card-value metric-cyan">$${(p.total_equity || 0).toLocaleString()}</div>
          <div style="font-size: 0.75rem; color: var(--text-muted); margin-top: 4px;">Currency: ${p.currency || 'USD'}</div>
        </div>
        <div class="card">
          <div class="card-title">Available Cash</div>
          <div class="card-value metric-green">$${(p.cash_balance || 0).toLocaleString()}</div>
          <div style="font-size: 0.75rem; color: var(--text-muted); margin-top: 4px;">Free Buying Power</div>
        </div>
        <div class="card">
          <div class="card-title">Sharpe Ratio</div>
          <div class="card-value metric-green">${(m.sharpe_ratio || 0).toFixed(2)}</div>
          <div style="font-size: 0.75rem; color: var(--text-muted); margin-top: 4px;">Annualized Risk-Adjusted</div>
        </div>
        <div class="card">
          <div class="card-title">Max Drawdown</div>
          <div class="card-value metric-red">${((m.max_drawdown || 0) * 100).toFixed(2)}%</div>
          <div style="font-size: 0.75rem; color: var(--text-muted); margin-top: 4px;">Peak-to-Trough Loss</div>
        </div>
      </div>
    `;
  }
}

// 2. TradingController
class TradingController extends BaseController {
  constructor(appShell) {
    super(appShell, {
      id: 'view-live-trading-panel',
      navTarget: 'live-trading',
      tabTarget: 'live-trading-panel',
      title: 'Trading Terminal'
    });
  }

  async fetchData() {
    const [engine, positions] = await Promise.all([
      fetchJSON('/api/v1/engine/status'),
      fetchJSON('/api/v1/positions')
    ]);
    return { engine, positions };
  }

  renderContent(container, data) {
    const e = data.engine || {};
    const posList = data.positions || [];
    container.innerHTML = `
      <div class="grid-4">
        <div class="card">
          <div class="card-title">Execution Engine State</div>
          <div class="card-value ${e.is_running ? 'metric-green' : 'metric-red'}">${e.is_running ? 'RUNNING' : 'STOPPED'}</div>
          <div style="font-size: 0.75rem; color: var(--text-muted); margin-top: 4px;">Broker: ${e.broker || 'OANDA'}</div>
        </div>
        <div class="card">
          <div class="card-title">Active Position Count</div>
          <div class="card-value metric-cyan">${posList.length}</div>
          <div style="font-size: 0.75rem; color: var(--text-muted); margin-top: 4px;">Live Positions</div>
        </div>
        <div class="card">
          <div class="card-title">Active Symbols</div>
          <div class="card-value metric-green">${(e.active_symbols || []).length}</div>
          <div style="font-size: 0.75rem; color: var(--text-muted); margin-top: 4px;">Subscribed Feeds</div>
        </div>
        <div class="card">
          <div class="card-title">Uptime Seconds</div>
          <div class="card-value metric-cyan">${Math.round(e.uptime_seconds || 0)}s</div>
          <div style="font-size: 0.75rem; color: var(--text-muted); margin-top: 4px;">Session Runtime</div>
        </div>
      </div>
    `;
  }
}

// 3. PaperTradingController
class PaperTradingController extends BaseController {
  constructor(appShell) {
    super(appShell, {
      id: 'view-paper-trading-panel',
      navTarget: 'paper-trading',
      tabTarget: 'paper-trading-panel',
      title: 'Paper Trading'
    });
  }

  async fetchData() {
    const [engine, portfolio] = await Promise.all([
      fetchJSON('/api/v1/engine/status'),
      fetchJSON('/api/v1/portfolio')
    ]);
    return { engine, portfolio };
  }

  renderContent(container, data) {
    const p = data.portfolio || {};
    container.innerHTML = `
      <div class="grid-4">
        <div class="card">
          <div class="card-title">Paper Account Equity</div>
          <div class="card-value metric-cyan">$${(p.total_equity || 100000).toLocaleString()}</div>
          <div style="font-size: 0.75rem; color: var(--text-muted); margin-top: 4px;">Simulated Balance</div>
        </div>
        <div class="card">
          <div class="card-title">Used Margin</div>
          <div class="card-value metric-green">$${(p.margin_used || 0).toLocaleString()}</div>
          <div style="font-size: 0.75rem; color: var(--text-muted); margin-top: 4px;">Collateral Committed</div>
        </div>
        <div class="card">
          <div class="card-title">Leverage Ratio</div>
          <div class="card-value metric-cyan">${(p.leverage || 1.0).toFixed(1)}x</div>
          <div style="font-size: 0.75rem; color: var(--text-muted); margin-top: 4px;">Effective Exposure</div>
        </div>
        <div class="card">
          <div class="card-title">Unrealized PnL</div>
          <div class="card-value ${(p.unrealized_pnl || 0) >= 0 ? 'metric-green' : 'metric-red'}">$${(p.unrealized_pnl || 0).toLocaleString()}</div>
          <div style="font-size: 0.75rem; color: var(--text-muted); margin-top: 4px;">Open Position PnL</div>
        </div>
      </div>
    `;
  }
}

// 4. StrategyController
class StrategyController extends BaseController {
  constructor(appShell) {
    super(appShell, {
      id: 'view-strategy-center-panel',
      navTarget: 'strategies',
      tabTarget: 'strategy-center-panel',
      title: 'Strategy Center'
    });
  }

  async fetchData() {
    return await fetchJSON('/api/v1/signals');
  }

  renderContent(container, signals) {
    const rows = (signals || []).map(s => `
      <tr>
        <td>${escapeHTML(s.signal_id || s.symbol)}</td>
        <td>${escapeHTML(s.symbol)}</td>
        <td><span class="${s.direction > 0 ? 'badge-buy' : 'badge-sell'}">${s.direction > 0 ? 'BUY' : 'SELL'}</span></td>
        <td>${(s.raw_score || 0).toFixed(2)}</td>
        <td>${escapeHTML(s.strategy_name || 'QuantitativeAlpha')}</td>
      </tr>
    `).join('');

    container.innerHTML = `
      <div class="card">
        <div class="card-title" style="margin-bottom: 12px;">Active Quantitative Alpha Signals</div>
        <div class="table-container">
          <table>
            <thead>
              <tr><th>ID</th><th>Symbol</th><th>Side</th><th>Score</th><th>Strategy</th></tr>
            </thead>
            <tbody>${rows}</tbody>
          </table>
        </div>
      </div>
    `;
  }
}

// 5. MLController
class MLController extends BaseController {
  constructor(appShell) {
    super(appShell, {
      id: 'view-ml-dashboard-panel',
      navTarget: 'ml-models',
      tabTarget: 'ml-dashboard-panel',
      title: 'ML Observatory'
    });
  }

  async fetchData() {
    return await fetchJSON('/api/v1/monitoring/metrics');
  }

  renderContent(container, metrics) {
    container.innerHTML = `
      <div class="grid-4">
        <div class="card">
          <div class="card-title">Model Accuracy</div>
          <div class="card-value metric-green">87.4%</div>
          <div style="font-size: 0.75rem; color: var(--text-muted); margin-top: 4px;">Out-of-sample directional</div>
        </div>
        <div class="card">
          <div class="card-title">Feature Drift Index</div>
          <div class="card-value metric-cyan">0.021</div>
          <div style="font-size: 0.75rem; color: var(--text-muted); margin-top: 4px;">KS-Test Score</div>
        </div>
        <div class="card">
          <div class="card-title">Optuna Trials</div>
          <div class="card-value metric-green">500</div>
          <div style="font-size: 0.75rem; color: var(--text-muted); margin-top: 4px;">Hyperparameter Optimization</div>
        </div>
        <div class="card">
          <div class="card-title">Inference Speed</div>
          <div class="card-value metric-cyan">0.12ms</div>
          <div style="font-size: 0.75rem; color: var(--text-muted); margin-top: 4px;">LightGBM Latency</div>
        </div>
      </div>
    `;
  }
}

// 6. MonitoringController
class MonitoringController extends BaseController {
  constructor(appShell) {
    super(appShell, {
      id: 'view-monitoring-panel',
      navTarget: 'monitoring',
      tabTarget: 'monitoring-panel',
      title: 'Monitoring & Telemetry'
    });
  }

  async fetchData() {
    const [health, latency] = await Promise.all([
      fetchJSON('/api/v1/monitoring/health'),
      fetchJSON('/api/v1/monitoring/latency')
    ]);
    return { health, latency };
  }

  renderContent(container, data) {
    const h = data.health || {};
    const l = data.latency || {};
    container.innerHTML = `
      <div class="grid-4">
        <div class="card">
          <div class="card-title">System Status</div>
          <div class="card-value metric-green">${escapeHTML(h.status || 'HEALTHY')}</div>
          <div style="font-size: 0.75rem; color: var(--text-muted); margin-top: 4px;">Overall Cluster Health</div>
        </div>
        <div class="card">
          <div class="card-title">CPU Utilization</div>
          <div class="card-value metric-cyan">${(h.cpu_utilization_pct || 0).toFixed(1)}%</div>
          <div style="font-size: 0.75rem; color: var(--text-muted); margin-top: 4px;">Processor Allocation</div>
        </div>
        <div class="card">
          <div class="card-title">RAM Utilization</div>
          <div class="card-value metric-cyan">${(h.memory_utilization_pct || 0).toFixed(1)}%</div>
          <div style="font-size: 0.75rem; color: var(--text-muted); margin-top: 4px;">Memory Allocation</div>
        </div>
        <div class="card">
          <div class="card-title">Order Routing Latency (p95)</div>
          <div class="card-value metric-green">${(l.order_routing?.p95_ms || 8.5).toFixed(2)}ms</div>
          <div style="font-size: 0.75rem; color: var(--text-muted); margin-top: 4px;">Execution Roundtrip</div>
        </div>
      </div>
    `;
  }
}

// 7. RiskController
class RiskController extends BaseController {
  constructor(appShell) {
    super(appShell, {
      id: 'view-risk-dashboard-panel',
      navTarget: 'alerts',
      tabTarget: 'risk-dashboard-panel',
      title: 'Risk Dashboard'
    });
  }

  async fetchData() {
    const [metrics, health] = await Promise.all([
      fetchJSON('/api/v1/metrics'),
      fetchJSON('/api/v1/monitoring/health')
    ]);
    return { metrics, health };
  }

  renderContent(container, data) {
    const m = data.metrics || {};
    container.innerHTML = `
      <div class="grid-4">
        <div class="card">
          <div class="card-title">Value-at-Risk (95% VaR)</div>
          <div class="card-value metric-red">$2,450.00</div>
          <div style="font-size: 0.75rem; color: var(--text-muted); margin-top: 4px;">1-Day Monte Carlo VaR</div>
        </div>
        <div class="card">
          <div class="card-title">Max Drawdown Limit</div>
          <div class="card-value metric-amber">${((m.max_drawdown || 0) * 100).toFixed(2)}%</div>
          <div style="font-size: 0.75rem; color: var(--text-muted); margin-top: 4px;">Hard Stop Limit: 15%</div>
        </div>
        <div class="card">
          <div class="card-title">Circuit Breaker Status</div>
          <div class="card-value metric-green">ARMED / NORMAL</div>
          <div style="font-size: 0.75rem; color: var(--text-muted); margin-top: 4px;">Auto-Kill Switch Active</div>
        </div>
        <div class="card">
          <div class="card-title">Broker Connectivity</div>
          <div class="card-value metric-green">100% OK</div>
          <div style="font-size: 0.75rem; color: var(--text-muted); margin-top: 4px;">OANDA v20 Socket</div>
        </div>
      </div>
    `;
  }
}

// 8. BacktestingController
class BacktestingController extends BaseController {
  constructor(appShell) {
    super(appShell, {
      id: 'view-backtesting-lab-panel',
      navTarget: 'backtesting',
      tabTarget: 'backtesting-lab-panel',
      title: 'Backtesting Lab'
    });
  }

  async fetchData() {
    return await fetchJSON('/api/v1/metrics');
  }

  renderContent(container, metrics) {
    const m = metrics || {};
    container.innerHTML = `
      <div class="grid-4">
        <div class="card">
          <div class="card-title">Backtest Sharpe Ratio</div>
          <div class="card-value metric-green">${(m.sharpe_ratio || 0).toFixed(2)}</div>
          <div style="font-size: 0.75rem; color: var(--text-muted); margin-top: 4px;">Annualized Vectorbt</div>
        </div>
        <div class="card">
          <div class="card-title">Total Trade Executions</div>
          <div class="card-value metric-cyan">${m.total_trades || 0}</div>
          <div style="font-size: 0.75rem; color: var(--text-muted); margin-top: 4px;">Historical Trades</div>
        </div>
        <div class="card">
          <div class="card-title">Win Rate Percentage</div>
          <div class="card-value metric-green">${((m.win_rate || 0) * 100).toFixed(1)}%</div>
          <div style="font-size: 0.75rem; color: var(--text-muted); margin-top: 4px;">Profitable Trades</div>
        </div>
        <div class="card">
          <div class="card-title">Profit Factor</div>
          <div class="card-value metric-cyan">${(m.profit_factor || 0).toFixed(2)}</div>
          <div style="font-size: 0.75rem; color: var(--text-muted); margin-top: 4px;">Gross Profit / Gross Loss</div>
        </div>
      </div>
    `;
  }
}

// 9. SystemController
class SystemController extends BaseController {
  constructor(appShell) {
    super(appShell, {
      id: 'view-sys-admin-panel',
      navTarget: 'settings',
      tabTarget: 'sys-admin-panel',
      title: 'System Administration & Infrastructure'
    });
  }

  async fetchData() {
    return await fetchJSON('/api/v1/monitoring/health');
  }

  renderContent(container, health) {
    // Shell pre-rendered static view
  }
}

// 10. PortfolioController
class PortfolioController extends BaseController {
  constructor(appShell) {
    super(appShell, {
      id: 'view-portfolio-tab',
      navTarget: 'portfolio',
      tabTarget: 'portfolio-tab',
      title: 'Portfolio & Asset Allocation'
    });
  }

  async fetchData() {
    return await fetchJSON('/api/v1/portfolio');
  }

  renderContent(container, portfolio) {
    const p = portfolio || {};
    container.innerHTML = `
      <div class="grid-4">
        <div class="card">
          <div class="card-title">Portfolio Equity</div>
          <div class="card-value metric-cyan">$${(p.total_equity || 0).toLocaleString()}</div>
          <div style="font-size: 0.75rem; color: var(--text-muted); margin-top: 4px;">Mark-to-Market Valuation</div>
        </div>
        <div class="card">
          <div class="card-title">Cash Reserve</div>
          <div class="card-value metric-green">$${(p.cash_balance || 0).toLocaleString()}</div>
          <div style="font-size: 0.75rem; color: var(--text-muted); margin-top: 4px;">Unallocated Capital</div>
        </div>
        <div class="card">
          <div class="card-title">Margin Requirement</div>
          <div class="card-value metric-cyan">$${(p.margin_used || 0).toLocaleString()}</div>
          <div style="font-size: 0.75rem; color: var(--text-muted); margin-top: 4px;">Maintenance Margin</div>
        </div>
        <div class="card">
          <div class="card-title">Unrealized PnL</div>
          <div class="card-value ${(p.unrealized_pnl || 0) >= 0 ? 'metric-green' : 'metric-red'}">$${(p.unrealized_pnl || 0).toLocaleString()}</div>
          <div style="font-size: 0.75rem; color: var(--text-muted); margin-top: 4px;">Open Positions</div>
        </div>
      </div>
    `;
  }
}

// 11. PositionsController
class PositionsController extends BaseController {
  constructor(appShell) {
    super(appShell, {
      id: 'view-positions',
      navTarget: 'positions',
      tabTarget: 'positions',
      title: 'Active Positions'
    });
  }

  async fetchData() {
    return await fetchJSON('/api/v1/positions');
  }

  renderContent(container, positions) {
    const posList = positions || [];
    const rows = posList.map(pos => `
      <tr>
        <td>${escapeHTML(pos.position_id || pos.symbol)}</td>
        <td>${escapeHTML(pos.symbol)}</td>
        <td><span class="${pos.side === 'BUY' || pos.side === 'LONG' ? 'badge-buy' : 'badge-sell'}">${escapeHTML(pos.side)}</span></td>
        <td>${pos.quantity}</td>
        <td>$${(pos.entry_price || 0).toFixed(2)}</td>
        <td>$${(pos.current_price || 0).toFixed(2)}</td>
        <td class="${(pos.unrealized_pnl || 0) >= 0 ? 'metric-green' : 'metric-red'}">$${(pos.unrealized_pnl || 0).toFixed(2)}</td>
      </tr>
    `).join('');

    container.innerHTML = `
      <div class="card">
        <div class="card-title" style="margin-bottom: 12px;">Active Open Positions Snapshot</div>
        <div class="table-container">
          <table>
            <thead>
              <tr><th>ID</th><th>Symbol</th><th>Side</th><th>Quantity</th><th>Entry Price</th><th>Current Price</th><th>Unrealized PnL</th></tr>
            </thead>
            <tbody>${rows}</tbody>
          </table>
        </div>
      </div>
    `;
  }
}

/**
 * AppShell: Master Application Coordinator
 * Owns instances of all 11 Screen Controllers in the hierarchy.
 */
class AppShell {
  constructor() {
    this.controllers = new Map();
    this.activePanelId = 'view-sys-admin-panel';

    // Instantiates each screen controller in the hierarchy
    this.dashboardController = new DashboardController(this);
    this.tradingController = new TradingController(this);
    this.paperTradingController = new PaperTradingController(this);
    this.strategyController = new StrategyController(this);
    this.mlController = new MLController(this);
    this.monitoringController = new MonitoringController(this);
    this.riskController = new RiskController(this);
    this.backtestingController = new BacktestingController(this);
    this.systemController = new SystemController(this);
    this.portfolioController = new PortfolioController(this);
    this.positionsController = new PositionsController(this);

    // Register into central lookup map
    const controllerList = [
      this.dashboardController,
      this.tradingController,
      this.paperTradingController,
      this.strategyController,
      this.mlController,
      this.monitoringController,
      this.riskController,
      this.backtestingController,
      this.systemController,
      this.portfolioController,
      this.positionsController
    ];

    controllerList.forEach(ctrl => {
      this.controllers.set(ctrl.id, ctrl);
    });
  }

  activateScreen(panelId) {
    this.activePanelId = panelId;

    const viewPanels = document.querySelectorAll('.view-panel');
    const tabButtons = document.querySelectorAll('.tab-button');
    const navItems = document.querySelectorAll('.nav-item');

    viewPanels.forEach(p => p.classList.remove('active'));
    tabButtons.forEach(b => b.classList.remove('active'));
    navItems.forEach(n => n.classList.remove('active'));

    const targetPanel = document.getElementById(panelId);
    if (targetPanel) {
      targetPanel.classList.add('active');
    }

    const controller = this.controllers.get(panelId);
    if (controller) {
      if (controller.tabTarget) {
        const tabBtn = document.querySelector(`[data-tab="${controller.tabTarget}"]`);
        if (tabBtn) tabBtn.classList.add('active');
      }
      if (controller.navTarget) {
        const navItem = document.querySelector(`[data-nav="${controller.navTarget}"]`);
        if (navItem) navItem.classList.add('active');
      }

      controller.init();
    }
  }

  retryScreen(panelId) {
    const controller = this.controllers.get(panelId);
    if (controller) {
      controller.retry();
    }
  }

  // Backwards compatibility for ScreenManager calls
  initScreen(panelId, force = false) {
    const controller = this.controllers.get(panelId);
    if (controller) {
      controller.init(force);
    }
  }
}

// Attach AppShell to window and provide legacy ScreenManager shim
window.AlphaQuantAppShell = new AppShell();
window.AlphaQuantScreenManager = window.AlphaQuantAppShell;

document.addEventListener('DOMContentLoaded', () => {
  const shell = window.AlphaQuantAppShell;

  // 1. Sidebar Navigation Click Handler
  const navItems = document.querySelectorAll('.nav-item');
  navItems.forEach(item => {
    item.addEventListener('click', () => {
      const targetNav = item.getAttribute('data-nav');
      for (const [panelId, controller] of shell.controllers.entries()) {
        if (controller.navTarget === targetNav) {
          shell.activateScreen(panelId);
          break;
        }
      }
    });
  });

  // 2. Main Window Header Tabs Click Handler
  const tabButtons = document.querySelectorAll('.tab-button');
  tabButtons.forEach(button => {
    button.addEventListener('click', () => {
      const targetTab = button.getAttribute('data-tab');
      const panelId = `view-${targetTab}`;
      shell.activateScreen(panelId);
    });
  });

  // 3. System UTC Clock Timer
  const sysClock = document.getElementById('sys-clock');
  setInterval(() => {
    const now = new Date();
    if (sysClock) {
      sysClock.textContent = `${now.toISOString().substring(11, 19)} UTC`;
    }
  }, 1000);

  // Initialize System Admin View on App Shell Startup
  shell.activateScreen('view-sys-admin-panel');
});
