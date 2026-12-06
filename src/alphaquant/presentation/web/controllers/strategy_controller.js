// AlphaQuant AI - Strategy Controller

import { BaseController } from '../core/base_controller.js';
import { fetchJSON, escapeHTML } from '../core/utils.js';

export class StrategyController extends BaseController {
  constructor(appShell) {
    super(appShell, {
      id: 'view-strategy-center-panel',
      navTarget: 'strategies',
      tabTarget: 'strategy-center-panel',
      title: 'Strategy Center',
      apiDependencies: ['/api/v1/signals'],
      wsEndpoint: null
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
