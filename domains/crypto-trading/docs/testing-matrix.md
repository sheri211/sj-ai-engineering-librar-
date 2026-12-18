# Trading System Test Matrix

| Layer | Required tests | Failure behavior |
|---|---|---|
| Market data | malformed payload, duplicate/out-of-order event, stale feed, gap, reconnect | mark unhealthy; block strategy orders |
| Normalization | decimal precision, IRT/IRR conversion, timezone, symbol aliases | reject invalid record; never guess |
| Indicators | deterministic fixtures, warm-up, NaN/zero division, boundary values | strategy emits no signal |
| Strategy | deterministic replay, no future data, regime transitions, parameter perturbation | fail experiment / quarantine strategy |
| Backtest | fees, spread, slippage, partial fill, rejected order, latency, market gaps | report invalid if assumptions absent |
| Risk | order cap, exposure cap, daily loss, drawdown, stale data, kill switch | reject order and audit reason |
| Execution | duplicate submit, timeout, cancel race, partial fill, out-of-order updates | reconcile; no blind retry |
| Ledger | idempotent fill processing, fee accounting, restart recovery | stop live mode on mismatch |
| API adapter | auth failure, permission denial, 429, 5xx, schema change | bounded backoff or stop |
| Security | secret scan, log redaction, TLS, dependency audit, path traversal | block release |
| UI | mode clarity, Persian RTL, emergency stop, error states | block release for ambiguous live state |
| Packaging | clean Windows install, upgrade, rollback, signature verification | reject unsigned or downgrade package |

## Minimum quality gates
- Every critical risk and execution branch has automated tests.
- Property tests cover order quantity/price rounding and accounting invariants.
- Fault-injection tests cover network disconnect during order submission.
- Paper soak test covers restart and reconciliation.
- No live release based solely on a successful unit-test suite.
