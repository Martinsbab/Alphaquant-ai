// AlphaQuant AI - Base Controller Abstract Class

import { escapeHTML, isDataEmpty } from './utils.js';

/**
 * BaseController: Abstract base class for all screen controllers in the App Shell.
 */
export class BaseController {
  constructor(appShell, config) {
    this.appShell = appShell;
    this.id = config.id;
    this.navTarget = config.navTarget;
    this.tabTarget = config.tabTarget;
    this.title = config.title;
    this.apiDependencies = config.apiDependencies || [];
    this.wsEndpoint = config.wsEndpoint || null;

    this.initialized = false;
    this.loading = false;
    this.error = null;
    this.data = null;
    this.wsSocket = null;
  }

  async init(force = false) {
    if (this.initialized && !force && !this.error) {
      return;
    }

    this.loading = true;
    this.error = null;
    this.renderState('loading');

    try {
      this.data = await this.fetchData();
      this.initialized = true;
      this.loading = false;

      if (isDataEmpty(this.data)) {
        this.renderState('empty');
      } else {
        this.renderState('content');
      }

      this.setupWebSocket();
    } catch (err) {
      console.error(`[AlphaQuant AI] ${this.constructor.name} ('${this.id}') initialization failed:`, err);
      this.loading = false;
      this.error = err;
      this.renderState('error');
    }
  }

  setupWebSocket() {
    if (!this.wsEndpoint || this.wsSocket) return;
    try {
      const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
      const wsUrl = `${protocol}//${window.location.host}${this.wsEndpoint}`;
      this.wsSocket = new WebSocket(wsUrl);

      this.wsSocket.onmessage = (event) => {
        try {
          const msg = JSON.parse(event.data);
          this.handleWebSocketMessage(msg);
        } catch (e) {
          console.error(`[AlphaQuant AI] WS parse error in ${this.id}:`, e);
        }
      };

      this.wsSocket.onerror = (err) => {
        console.warn(`[AlphaQuant AI] WS error in ${this.id}:`, err);
      };

      this.wsSocket.onclose = () => {
        this.wsSocket = null;
      };
    } catch (err) {
      console.warn(`[AlphaQuant AI] Could not establish WS in ${this.id}:`, err);
    }
  }

  handleWebSocketMessage(msg) {
    // Child controllers override if needed
  }

  cleanup() {
    if (this.wsSocket) {
      try {
        this.wsSocket.close();
      } catch (e) {
        // Ignore close error
      }
      this.wsSocket = null;
    }
  }

  retry() {
    this.init(true);
  }

  async fetchData() {
    return null;
  }

  renderContent(container, data) {
    // Child controllers override
  }

  renderState(state) {
    const panel = document.getElementById(this.id);
    if (!panel) return;

    const stateContainer = panel.querySelector('.screen-state-container');
    const contentContainer = panel.querySelector('.screen-content-container');

    if (state === 'loading') {
      if (stateContainer) {
        stateContainer.style.display = 'block';
        stateContainer.innerHTML = `
          <div class="state-card state-loading">
            <div class="spinner"></div>
            <p>Loading real-time telemetry & API metrics...</p>
          </div>`;
      }
      if (contentContainer) contentContainer.style.display = 'none';
    } else if (state === 'error') {
      if (stateContainer) {
        stateContainer.style.display = 'block';
        stateContainer.innerHTML = `
          <div class="state-card state-error">
            <div class="state-icon text-red">⚠️</div>
            <h3>Telemetry Service Connection Failed</h3>
            <p>${escapeHTML(this.error ? this.error.message : 'Network failure')}</p>
            <button class="btn-retry" onclick="window.AlphaQuantAppShell.retryScreen('${this.id}')">Retry Connection</button>
          </div>`;
      }
      if (contentContainer) contentContainer.style.display = 'none';
    } else if (state === 'empty') {
      if (stateContainer) {
        stateContainer.style.display = 'block';
        stateContainer.innerHTML = `
          <div class="state-card state-empty">
            <div class="state-icon text-muted">📊</div>
            <h3>No Data Records Found</h3>
            <p>No active data streams or telemetry metrics are currently recorded for this module.</p>
          </div>`;
      }
      if (contentContainer) contentContainer.style.display = 'none';
    } else if (state === 'content') {
      if (stateContainer) stateContainer.style.display = 'none';
      if (contentContainer) {
        contentContainer.style.display = 'block';
        this.renderContent(contentContainer, this.data);
      }
    }
  }
}
