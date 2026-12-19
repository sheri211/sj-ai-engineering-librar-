# Execution-latency order-book replay

## Purpose

`sj_trader.execution_latency` evaluates explicit latency scenarios between a
signal decision and a simulated order-arrival timestamp. Each scenario is the
sum of three separately named assumptions:

- `processing_ms`: local signal/risk/order preparation;
- `network_ms`: assumed network transit;
- `exchange_arrival_ms`: additional assumed transit/arrival allowance.

For each intent, the replay reference time is:

`arrival_time_ms = decision_time_ms + processing_ms + network_ms + exchange_arrival_ms`

The existing point-in-time replay selects only the latest local order-book
snapshot captured at or before that arrival timestamp. It separately checks
exchange timestamp validity and capture/exchange freshness. A later snapshot
is never used, and a stale or invalid latest eligible snapshot is not replaced
by an older one.

## API

- `LatencyScenario`: named non-negative integer latency assumptions.
- `DelayedOrderIntent`: signal decision time, buy/sell side and positive
  Decimal base quantity.
- `evaluate_latency_scenarios(...)`: evaluates up to 100 unique scenarios
  against locally stored snapshots and returns a replay report per scenario.

The scenario values are explicit inputs, not learned or measured latency
distributions. No latency percentile is claimed unless the user supplies
measured, timestamped latency observations and a separate calibration method.

## Interpretation and limitations

1. The engine estimates visible depth at simulated arrival; it does not prove
   exchange order acceptance or actual execution.
2. It does not model queue priority, hidden liquidity, cancellations, book
   updates between snapshots, matching-engine processing, order expiry, or
   partial-fill lifecycle after arrival.
3. Snapshot cadence and freshness can materially limit evidence. Missing,
   stale and invalid observations remain uncovered.
4. The result is hypothetical and does not change backtest PnL. It must not be
   added to fee/spread/slippage costs without a documented decomposition that
   avoids double counting.
5. The module is research-only. It has no private API client and cannot place,
   cancel, or amend orders. Live trading remains disabled.
