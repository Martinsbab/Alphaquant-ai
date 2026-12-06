// AlphaQuant AI - Backtesting Controller

import { BaseController } from '../core/base_controller.js';
import { fetchJSON } from '../core/utils.js';

export class BacktestingController extends BaseController {
  constructor(appShell) {
    super(appShell, {
      id: 'view-backtesting-lab-panel',
      navTarget: 'backtesting',
      tabTarget: 'backtesting-lab-panel',
      title: 'Backtesting Lab',
      apiDependencies: ['/api/v1/metrics'],
      wsEndpoint: null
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
