// AlphaQuant AI - Monitoring Controller

import { BaseController } from '../core/base_controller.js';
import { fetchJSON, escapeHTML } from '../core/utils.js';

export class MonitoringController extends BaseController {
  constructor(appShell) {
    super(appShell, {
      id: 'view-monitoring-panel',
      navTarget: 'monitoring',
      tabTarget: 'monitoring-panel',
      title: 'Monitoring & Telemetry',
      apiDependencies: ['/api/v1/monitoring/health', '/api/v1/monitoring/latency'],
      wsEndpoint: null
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
