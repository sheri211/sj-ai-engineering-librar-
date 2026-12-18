# SJ Autonomous Crypto Trader — Architecture

## 1. System boundaries
A Windows desktop application with a local asynchronous trading service. The exchange adapter is the only component allowed to communicate with Nobitex. Strategy code emits proposals; it never submits orders directly. A separate risk gateway authorizes every order.

## 2. Components
1. **Market data** — REST snapshots and documented WebSocket streams; timestamp, sequence, freshness and gap tracking.
2. **Normalizer** — Decimal-safe prices/quantities, canonical symbols, explicit toman/rial conversion, UTC timestamps.
3. **Research store** — immutable raw observations plus normalized SQLite records and schema migrations.
4. **Feature engine** — deterministic indicators/features with point-in-time semantics.
5. **Strategy runtime** — versioned strategy specs, deterministic inputs, no exchange credentials.
6. **Portfolio & risk gateway** — balances, open orders, exposure, fee/slippage estimates, order-size and loss limits, kill switch.
7. **Execution engine** — idempotent client order intent, submit/cancel/status, timeout reconciliation; never assume a timed-out request failed.
8. **Reconciler** — compare local ledger with exchange balances, orders, fills and fees after reconnect/restart.
9. **Audit journal** — append-only decision, risk, request metadata and state transitions; redact secrets.
10. **UI** — Persian RTL, clear mode badge, balances, positions, orders, health, risk limits and emergency stop.

## 3. Mandatory state machine
`CREATED → RISK_CHECKED → SUBMITTING → ACKNOWLEDGED → PARTIALLY_FILLED/FILLED`; alternate terminal or recovery states include `REJECTED`, `CANCEL_PENDING`, `CANCELED`, `UNKNOWN_REQUIRES_RECONCILIATION`. Network timeout must enter UNKNOWN, not trigger blind resubmission.

## 4. Modes
- **Research:** offline analysis only.
- **Backtest:** historical simulation with fees, spread, slippage, latency assumptions and realistic fill rules.
- **Paper:** live market data, simulated execution; cannot call private order endpoints.
- **Live:** separate adapter capability and explicit opt-in; disabled by default. Risk gateway and kill switch cannot be bypassed by a strategy.

## 5. Security
- Use a dedicated API credential with only required read/trade permissions; withdrawals must remain disabled.
- Store secrets in Windows Credential Manager/OS-protected storage. Never put keys in source, config committed to Git, logs, screenshots or crash dumps.
- Do not ask for or store account password or OTP seed unless a separately reviewed authentication design strictly requires it.
- Revoke any previously exposed API credential and create a new restricted credential.
- Validate API authentication behavior against the official docs and the user's actual account/network before implementation. Official docs currently state automated login has an Iran-IP requirement; do not build a Germany-hosted auto-login assumption. Prefer a user-provisioned token if supported for the required endpoints.
- Restrict outbound network destinations; TLS verification on; bounded timeouts; rate-limit handling; no blind retries on non-idempotent order requests.

## 6. Reliability
- Startup recovery must reconcile exchange state before any live order is permitted.
- Clock synchronization, stale-data circuit breaker, WebSocket gap detection, REST fallback and bounded reconnect.
- Persist order intent before network submission.
- Atomic DB transactions for ledger updates; migrations and backup/restore tests.
- Kill switch blocks new orders and optionally cancels open orders according to a separately configured policy.

## 7. Acceptance gates
No live release until: API contract tests, paper soak, restart/reconciliation tests, duplicate-order tests, risk-limit tests, secret scanning, dependency audit, reproducible Windows build, and documented operational runbook all pass. Passing unit tests alone is insufficient.
