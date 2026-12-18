# Trading Platform Requirements & Definition of Done

## Product boundary
Windows-first, Persian RTL desktop product for Nobitex spot trading. Initial market BTCIRT. Research, backtest and paper modes are first-class. Live mode is disabled by default and is a separate capability.

## Market data
- Official REST and WebSocket only; document endpoint, schema, auth scope and rate limits.
- Store exchange timestamp and local receive timestamp; use UTC internally.
- Validate sequence/order, duplicate events, missing intervals, stale feeds, malformed values and reconnect gaps.
- Persist raw immutable payloads (with secrets and personal data excluded) plus normalized decimal-safe records.
- Build candle bars from trades when appropriate; record candle source and interval semantics.
- Do not silently fill missing market data; mark gaps and exclude affected samples.

## Trading instruments and money
- Explicitly model base/quote asset and exchange symbol mapping.
- Distinguish IRR and IRT rigorously; no implicit factor-of-ten conversions.
- Decimal arithmetic only for price, quantity, fee, balance and notional.
- Fetch tick size, quantity step, min/max order and market status from authoritative metadata where available.
- Reject unknown precision and unsupported order type.

## Strategy contracts
Every strategy must declare: hypothesis, inputs, timeframe, warm-up, entry/exit, sizing interface, max holding time, regime assumptions, expected turnover, failure modes, parameter ranges, data needs, costs and evaluation evidence.
Strategies emit typed proposals only. No strategy receives exchange credentials or network-order capability.

## Risk gateway
- Pre-trade checks: mode, market status, data freshness, spread, depth, balance, open orders, precision, min size, exposure, order cap, daily loss, drawdown and system health.
- Post-trade checks: fill price, fees, realized/unrealized PnL, exposure, inventory, slippage and reconciliation.
- Hard stop blocks new orders and cannot be disabled by strategy code.
- Risk limits are versioned, audited and require explicit user action to increase.

## Execution and state
- Persist order intent before sending request.
- Model accepted, rejected, open, partially filled, filled, cancel pending, canceled, expired and unknown states.
- Network timeout after submit is UNKNOWN; query/reconcile before retry.
- Handle partial fills, cancel races, duplicate events and out-of-order updates.
- Reconcile local ledger with exchange balances, open orders, fills and fees at startup and periodically.
- No blind retry of non-idempotent order submissions.

## Backtest / paper
- Event-driven fills with realistic order-book or conservative fill assumptions.
- Fees, spread, slippage, latency, market impact, partial fills, minimum sizes and rejected orders.
- No look-ahead, survivorship, leakage, random time shuffling or same-bar optimistic fills.
- Include walk-forward and untouched out-of-sample evaluation.
- Paper mode must be technically unable to call private order endpoints.

## Security / operations
- API keys in Windows Credential Manager or DPAPI-backed secure store; never in Git, config files, logs or crash reports.
- Separate read-only and trade-enabled credentials if the exchange supports granular scopes.
- Withdrawals disabled; least privilege; IP allow-list and expiry where supported.
- TLS validation, endpoint allow-list, bounded timeouts, rate-limit backoff and dependency pinning.
- Structured redacted logs, append-only audit events, backup/restore, crash recovery and clock monitoring.
- Update mechanism must verify signed artifacts and prevent downgrade.

## UX
- Persistent, unmistakable mode indicator: RESEARCH / BACKTEST / PAPER / LIVE.
- Live mode requires deliberate two-step enablement and visible risk summary.
- Dashboard: market health, data freshness, balance, open orders, exposure, PnL, drawdown, fees, strategy state and last reconciliation.
- Emergency stop always visible; distinguish stop-new-orders from cancel-open-orders.
- Explain every proposed/blocked/placed order with strategy reason and risk-check results.

## Release gates
1. Requirements and threat model reviewed.
2. API contract tests pass against official docs.
3. Unit/property/integration tests pass.
4. Historical replay and data-quality tests pass.
5. Paper soak test passes across disconnect/restart scenarios.
6. Reconciliation, duplicate submission and partial fill tests pass.
7. Secret/dependency/license scans pass.
8. Reproducible Windows package and signed update tested.
9. Live capability remains locked until separately approved.
