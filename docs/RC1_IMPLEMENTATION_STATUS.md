# RC1 implementation status — 16 December 2026

This branch is a safety and frontend stabilization slice, not a release candidate.
The original audited repository returned fabricated order IDs, account values and
market ticks; the shell had tabs without matching panels and infrastructure cards
with hardcoded success claims.

## Implemented and checked

- Order, portfolio, position, performance, signal and engine REST routes now
  require signed JWTs with explicit scopes (401 without a token, 403 without a
  required scope), then respond with HTTP 503 until authoritative services are
  connected. Token validation verifies expiry, issuer and audience. No identity
  store or credential-based token issuance is integrated yet.
- Market, order and position WebSockets close with policy code 1008.
- The ten requested areas have navigable panels; unavailable services show an
  error or explicit unavailable state. Nonexistent tabs and fabricated system
  logs were removed.
- Monitoring no longer reports broker connectivity as connected by default,
  generates drift results from static samples, or permits unauthenticated
  manual alerts. Financial gauges are absent until metrics are supplied.
- CORS defaults to local origins with no credentials; staging and production
  reject wildcard origins and weak JWT secrets. Compose requires the explicit
  `API_CORS_ORIGINS` JSON array from the staging environment. Root health
  reports DEGRADED.
- Compose requires database and staging secrets; the Dockerfile installs the
  declared package and runs one API worker; Prometheus mounts tracked config.
- CI triggers on the repository's current `master` branch.
- Focused tests: 16 passed. JavaScript syntax and Python compilation passed.
- Editable package install resolved after requiring SQLAlchemy's asyncio
  dependency. The full unit suite (with importlib collection) reported
  210 passed locally after declaring aiosqlite, repairing duplicate test
  collection and correcting outdated tests. The sample validation strategy is
  rejected because its Monte Carlo drawdown breaches the existing 25% limit.
- Broker factories and direct adapter connection, balance, order submission
  and cancellation now fail closed. The adapters still need actual broker API
  implementations, credentials, contract tests and certification.
- Critical Ruff diagnostics for syntax and undefined runtime names pass. The
  broader configured Ruff rules still report substantial legacy debt; CI now
  labels its focused gate accurately. MyPy is diagnostic only (`|| true`).
- The focused unit CI command passed 212 tests with approximately 67.5% measured coverage,
  below the earlier 95% claim. The broader integration suite currently has
  20 passing, 23 failing and 12 erroring scenarios. These failures include
  tests that expect synthetic broker/REST success, outdated entity contracts,
  and a risk test that assumes the kill switch starts disarmed. They are not
  currently part of the CI workflow and remain release blockers.
- Local paper-broker execution now rejects unbacked sells, duplicate order IDs,
  nonpositive ticks and unsupported order types. Limit orders wait for an actual
  crossing tick. Rejected immediate fills return a failed broker response;
  execution callbacks do not apply an in-process fill twice. Invalid paper
  order amendments are refused. Six focused safety tests pass, and the full
  local unit suite reports 218 passed. This broker is still process-local and
  is not connected to the authenticated REST API or persistent order ledger.

## Still blocking RC1

1. Implement identity, roles and authorization for every trading REST and
   WebSocket operation. Validate staging secrets and test refusal paths.
2. Connect an isolated persisted paper account, broker abstraction, risk
   checks, idempotent order handling, executions, positions and portfolio.
3. Wire each screen to an authoritative contract. Add market data, backtest
   runs, model registry, validated risk metrics, health probes and alerts.
4. Remediate the full Ruff and MyPy baselines; run full integration,
   security, load, Docker build, backup/restore and staging acceptance tests.
5. Review release evidence before tagging or deploying RC1. Live capital
   requires separate authorization and risk/security sign-off.

No historical throughput, latency, recovery or coverage claim has been
reproduced for this branch. Docker and staging were not exercised here.
