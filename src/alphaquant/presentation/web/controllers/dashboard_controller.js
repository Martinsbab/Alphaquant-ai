// AlphaQuant AI - Dashboard Controller

import { BaseController } from '../core/base_controller.js';
import { fetchJSON } from '../core/utils.js';

export class DashboardController extends BaseController {
  constructor(appShell) {
    super(appShell, {
      id: 'view-dashboard-panel',
      navTarget: 'dashboard',
      tabTarget: 'dashboard-panel',
      title: 'Executive Summary',
      apiDependencies: ['/api/v1/portfolio', '/api/v1/metrics'],
      wsEndpoint: null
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
