# Nobitex Contract Verification Checklist

Status: research checklist; not a claim that every private endpoint has been verified.  
Primary authority: [Nobitex API documentation](https://apidocs.nobitex.ir/).

## Verification record required per endpoint

Record the exact official documentation URL/section, access date, API version if stated, HTTP method, host, path, authentication method, required permission, request schema, response schema, error schema, rate-limit behavior, pagination, precision/limits, and whether the operation is read-only or state-changing. Attach sanitized fixtures and contract-test results. Never store API keys, account identifiers, or private response data in fixtures.

## Required endpoint families

| Family | Intended use | Release requirement |
|---|---|---|
| Public market data | Ticker, depth, trades, candles, market metadata | Verify schema, timestamps, symbol mapping, freshness and limits |
| Account profile/balances | Read-only account state | Verify least-privilege read permission and redact identifiers |
| Open orders/order status | Reconciliation | Verify stable identifiers, terminal states and unknown outcomes |
| Trade/fill history | Ledger reconciliation | Verify pagination, fee asset, quantity and timestamps |
| Place order | Explicitly gated spot execution only | Verify exact semantics, precision, minimums, idempotency limitations and error ambiguity |
| Cancel order | Explicitly gated cancellation | Verify cancel/partial-fill race and reconciliation behavior |
| WebSocket | Public stream initially | Verify subscriptions, heartbeat, sequence semantics, reconnect and snapshot recovery |

## Non-negotiable constraints

- Documentation is the source of truth; do not infer private endpoints from UI traffic or third-party wrappers.
- No undocumented endpoint, guessed payload field, or assumed permission.
- Read-only adapter and paper mode must not import or call private order functions.
- A timeout on a state-changing request means outcome unknown until reconciled; never blindly retry an order.
- Withdrawal, transfer, borrowing, margin, futures and short-selling are prohibited in this product scope.
- Germany-origin connectivity and account eligibility must be checked against current Nobitex terms and official support. Do not bypass geographic or account restrictions with proxies or VPNs.
- If official documentation is ambiguous, mark the endpoint blocked pending clarification.

## Exit criteria

A contract item is verified only when official documentation is captured, request/response fixtures are sanitized, schema tests pass, permission boundaries are tested, and failure/timeout behavior is covered. This checklist alone does not establish that the API is currently reachable or that a user's account can use it.
