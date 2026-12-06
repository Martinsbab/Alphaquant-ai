// AlphaQuant AI - ML Controller

import { BaseController } from '../core/base_controller.js';
import { fetchJSON } from '../core/utils.js';

export class MLController extends BaseController {
  constructor(appShell) {
    super(appShell, {
      id: 'view-ml-dashboard-panel',
      navTarget: 'ml-models',
      tabTarget: 'ml-dashboard-panel',
      title: 'ML Observatory',
      apiDependencies: ['/api/v1/monitoring/metrics'],
      wsEndpoint: null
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
