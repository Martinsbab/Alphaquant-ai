// AlphaQuant AI - Portfolio Controller

import { BaseController } from '../core/base_controller.js';
import { fetchJSON } from '../core/utils.js';

export class PortfolioController extends BaseController {
  constructor(appShell) {
    super(appShell, {
      id: 'view-portfolio-tab',
      navTarget: 'portfolio',
      tabTarget: 'portfolio-tab',
      title: 'Portfolio & Asset Allocation',
      apiDependencies: ['/api/v1/portfolio'],
      wsEndpoint: null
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
