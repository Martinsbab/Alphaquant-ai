// AlphaQuant AI - Paper Trading Controller

import { BaseController } from '../core/base_controller.js';
import { fetchJSON } from '../core/utils.js';

export class PaperTradingController extends BaseController {
  constructor(appShell) {
    super(appShell, {
      id: 'view-paper-trading-panel',
      navTarget: 'paper-trading',
      tabTarget: 'paper-trading-panel',
      title: 'Paper Trading',
      apiDependencies: ['/api/v1/engine/status', '/api/v1/portfolio'],
      wsEndpoint: null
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
