# RC1 implementation status — 14 December 2026

This branch is a safety and frontend stabilization slice, not a release candidate.
The original audited repository returned fabricated order IDs, account values and
market ticks; the shell had tabs without matching panels and infrastructure cards
with hardcoded success claims.

## Implemented and checked

- Order, portfolio, position, performance, signal and engine REST routes now
  respond with HTTP 503 until authenticated authoritative services are connected.
- Market, order and position WebSockets close with policy code 1008.
- The ten requested areas have navigable panels; unavailable services show an
  error or explicit unavailable state. Nonexistent tabs and fabricated system
  logs were removed.
- Monitoring no longer reports broker connectivity as connected by default,
  generates drift results from static samples, or permits unauthenticated
  manual alerts. Financial gauges are absent until metrics are supplied.
- Compose requires database and staging secrets; the Dockerfile installs the
  declared package and runs one API worker; Prometheus mounts tracked config.
- CI triggers on the repository's current `master` branch.
- Focused tests: 16 passed. JavaScript syntax and Python compilation passed.
- Editable package install resolved after requiring SQLAlchemy's asyncio
  dependency. The full unit suite (with importlib collection) reported
  191 passed, 10 failed and 5 errors. Broker adapter construction, database
  tests, feature storage, settings, validation and load tests remain failing.

## Still blocking RC1

1. Implement identity, roles and authorization for every trading REST and
   WebSocket operation. Validate staging secrets and test refusal paths.
2. Connect an isolated persisted paper account, broker abstraction, risk
   checks, idempotent order handling, executions, positions and portfolio.
3. Wire each screen to an authoritative contract. Add market data, backtest
   runs, model registry, validated risk metrics, health probes and alerts.
4. Repair existing test failures/collection and lint; run full integration,
   security, load, Docker build, backup/restore and staging acceptance tests.
5. Review release evidence before tagging or deploying RC1. Live capital
   requires separate authorization and risk/security sign-off.

No historical throughput, latency, recovery or coverage claim has been
reproduced for this branch. Docker and staging were not exercised here.
