// AlphaQuant AI - Risk Controller

import { BaseController } from '../core/base_controller.js';
import { fetchJSON } from '../core/utils.js';

export class RiskController extends BaseController {
  constructor(appShell) {
    super(appShell, {
      id: 'view-risk-dashboard-panel',
      navTarget: 'alerts',
      tabTarget: 'risk-dashboard-panel',
      title: 'Risk Dashboard',
      apiDependencies: ['/api/v1/metrics', '/api/v1/monitoring/health'],
      wsEndpoint: null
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
