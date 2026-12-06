// AlphaQuant AI - Positions Controller

import { BaseController } from '../core/base_controller.js';
import { fetchJSON, escapeHTML } from '../core/utils.js';

export class PositionsController extends BaseController {
  constructor(appShell) {
    super(appShell, {
      id: 'view-positions',
      navTarget: 'positions',
      tabTarget: 'positions',
      title: 'Active Positions',
      apiDependencies: ['/api/v1/positions'],
      wsEndpoint: null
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
