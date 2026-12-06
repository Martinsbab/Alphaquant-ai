// AlphaQuant AI - Trading Controller

import { BaseController } from '../core/base_controller.js';
import { fetchJSON } from '../core/utils.js';

export class TradingController extends BaseController {
  constructor(appShell) {
    super(appShell, {
      id: 'view-live-trading-panel',
      navTarget: 'live-trading',
      tabTarget: 'live-trading-panel',
      title: 'Trading Terminal',
      apiDependencies: ['/api/v1/engine/status', '/api/v1/positions'],
      wsEndpoint: '/api/v1/ws/market'
    });
  }

  async fetchData() {
    const [engine, positions] = await Promise.all([
      fetchJSON('/api/v1/engine/status'),
      fetchJSON('/api/v1/positions')
    ]);
    return { engine, positions };
  }

  handleWebSocketMessage(msg) {
    // Handle real-time market updates when active
    if (msg && msg.type === 'TICK') {
      const el = document.getElementById('live-feed-ticker');
      if (el) el.textContent = `${msg.symbol}: $${msg.price}`;
    }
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
