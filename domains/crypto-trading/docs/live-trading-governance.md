# Live Trading Governance & Safety Specification

Status: mandatory design contract; not evidence that live trading is implemented.
Last reviewed: 2026-12-18.

## 1. Product intent and boundary
The application may eventually submit spot orders to Nobitex using a dedicated API Key supplied locally by the account owner. It must not ask for or store the account password or TOTP for routine API access. Initial market is BTCIRT only, subject to current market metadata validation.

Explicitly out of scope: withdrawals, deposits, internal transfers, margin, leverage, futures, options, borrowing, short positions, copy-trading other accounts, and exchange-policy circumvention.

## 2. Credential handling
- Accept only a dedicated Nobitex API Key credential set required by the current official API-key guide.
- Never ask the user to paste credentials into chat, GitHub issues, source files, screenshots, telemetry, crash reports, or logs.
- Store secrets locally using Windows Credential Manager or DPAPI-protected storage. Never store plaintext secrets in JSON, SQLite, environment dumps, or application logs.
- Keep public key/identifier and private signing material distinct; do not assume the API key is a single bearer token.
- Implement the exact signing algorithm, canonicalization, headers, timestamp/nonce rules and encoding from the current official Nobitex API-key guide. Do not copy a signing scheme from another exchange or infer it from old Token-auth examples.
- Redact all auth headers, signatures, key IDs where sensitive, and request bodies that may contain account data.
- Support key expiry, rotation, revocation and an explicit credential health check.
- Require minimum permissions: read/account visibility plus spot trading only if needed. Withdrawal permission must remain disabled. Apply IP restrictions where supported and compatible with the user's deployment network.

## 3. Execution authority separation
The strategy runtime emits a typed OrderIntent only. It has no credentials and no direct network access to private endpoints.
A single execution gateway validates every intent against:
1. Current mode and explicit user authorization.
2. Symbol allow-list and spot-only policy.
3. Market status, precision, quantity/price increments and minimum notional.
4. Fresh order book and maximum spread/slippage.
5. Available balance after fees and reserved/open orders.
6. Per-order, per-symbol, total exposure and daily loss limits.
7. Open-order count and duplicate-intent/idempotency checks.
8. Clock synchronization and exchange/API health.
9. Kill-switch and circuit-breaker state.

Any unknown, missing, stale or inconsistent input means reject closed (no order).

## 4. Modes and permissions
- RESEARCH: no exchange credentials and no order endpoint access.
- BACKTEST: deterministic historical simulation; no private API calls.
- PAPER: simulated fills only; private order endpoints are technically unreachable.
- LIVE-READONLY: authenticated balance/order-history reads only; no order placement.
- LIVE-SPOT: disabled by default; available only after all release gates and a separate explicit user action.

Mode changes are audited. Restarting the app must never silently restore LIVE-SPOT. Live enablement expires after a configurable session and requires re-confirmation after restart, key rotation, policy change, or material software update.

## 5. Order lifecycle and ambiguity
Persist an order intent before network submission. Assign a unique client order ID where supported and enforce local idempotency.
Lifecycle states include CREATED, RISK_APPROVED, SUBMITTING, ACKNOWLEDGED, PARTIALLY_FILLED, FILLED, CANCEL_PENDING, CANCELED, REJECTED, EXPIRED and UNKNOWN_REQUIRES_RECONCILIATION.
A timeout, connection reset, HTTP 5xx, malformed response or process crash after submission creates UNKNOWN_REQUIRES_RECONCILIATION. Never blindly resend. Query by client order ID/order ID and reconcile open orders, order history, fills and balances before any further action.
Book actual fills and fees, not requested quantities. Partial fills and cancel/fill races must be handled explicitly.

## 6. Market and money correctness
- Use Decimal/fixed-point arithmetic for all price, quantity, fee, balance and PnL calculations. Floating point is prohibited in financial state.
- Maintain explicit currency units. Do not silently conflate IRT (toman) and IRR (rial); conversion must be explicit, tested and displayed.
- Treat exchange metadata as authoritative for allowed pairs, precision, minimum/maximum order sizes, price bands, fees and market status. If the API does not expose a rule, mark it unknown and block orders requiring it.
- Validate timestamps, sequence/update continuity, crossed books, zero/negative values, duplicated events and stale data.
- Use exchange server time or measured clock offset; halt private signed requests if drift exceeds the official tolerance.
- Rate-limit per current official policy. On 429 or transient failures, use bounded exponential backoff with jitter only for safe reads. Never retry order creation without reconciliation.

## 7. Risk policy
All limits are explicit, visible, persisted, versioned and enforced server-side within the local application (not in the strategy).
Required limits:
- Maximum notional per order.
- Maximum cumulative open-order notional.
- Maximum asset and quote exposure.
- Maximum daily realized + unrealized loss.
- Maximum peak-to-trough drawdown.
- Maximum spread and estimated slippage.
- Maximum market-data age.
- Maximum consecutive API errors/rejections.
- Maximum number of open orders.
- Minimum free balance reserve.

No production default may silently authorize spending the entire wallet. Initial user-mentioned 1,000,000 toman is context for testing, not permission to risk that amount. Risk values must be deliberately configured and confirmed by the user.

## 8. Kill switch and circuit breakers
A prominent always-available STOP control must:
- Block all new order intents immediately.
- Cancel eligible open orders only if cancellation is confirmed safe and supported.
- Preserve reconciliation and account monitoring.
- Persist its state across restart until explicitly reset.
- Trigger on risk limit breach, stale market data, clock drift, repeated auth errors, unknown order state, reconciliation mismatch, storage failure or corrupted configuration.

Do not claim an order was canceled until exchange state confirms it.

## 9. Audit and observability
Append-only local audit events include timestamp, app/build version, mode, strategy/version, market, intent ID, risk decision/reasons, exchange request correlation IDs, response classification, order state transitions, fills, fees and operator actions. Never include secrets.
UI must distinguish signal, approved intent, submitted order, acknowledged order, partial fill and completed fill. A signal is never displayed as a trade.

## 10. Mandatory release gates
A live-capable release is blocked until all pass:
- Official API contract reviewed and version/date recorded.
- API-key signature implementation passes official examples and deterministic test vectors.
- Authenticated read-only tests pass from the intended deployment network and comply with Nobitex policy.
- Market metadata and currency-unit tests pass.
- Unit, integration, property-based and fault-injection tests pass.
- Backtests include fees, spread, slippage, latency, partial fills and rejected orders.
- Walk-forward/out-of-sample results are reproducible and compared with baselines.
- Paper trading runs for a defined observation period with zero unexplained reconciliation differences.
- Kill-switch, crash recovery, timeout ambiguity and duplicate-event tests pass.
- Security review confirms no secret leakage and no withdrawal capability.
- User reviews the exact limits and separately enables live spot mode.

Passing these gates does not imply profitability or remove market risk.

## 11. Operational truthfulness
The application must report the actual state: NOT_CONNECTED, READ_ONLY_CONNECTED, PAPER, LIVE_DISABLED, LIVE_ENABLED, DEGRADED or HALTED. Never show simulated balance/order/fill as exchange data. Never claim successful execution until confirmed by exchange state.
