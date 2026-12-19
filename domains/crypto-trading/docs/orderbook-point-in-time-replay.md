# Point-in-Time Order Book Replay

## Purpose

The replay engine estimates hypothetical market-order execution against locally
captured Nobitex public order-book snapshots. It is designed to avoid look-ahead
bias when matching a historical decision timestamp to an observable snapshot.

## Availability-time rule

For a decision at `decision_time_ms`, the engine selects the snapshot with the
greatest `captured_at_ms` satisfying:

```
captured_at_ms <= decision_time_ms
```

It does **not** select by exchange update time. The selected snapshot's exchange
timestamp is checked separately and a timestamp later than the decision is
rejected. Capture age and exchange-update age have independent maximum-age
limits. If the latest eligible snapshot is stale or invalid, the engine reports
that condition; it does not silently fall back to an older snapshot.

This is deliberately conservative. Local capture time is the earliest evidence
that the process had the response available. Exchange timestamps alone do not
prove when the local process received the data.

## Outputs

Each decision produces one of:

- `estimated`: visible depth fully covers the requested base quantity.
- `partial`: some visible quantity is executable in the static snapshot, but
  the remaining quantity is unfilled and is not extrapolated.
- `missing`: no snapshot had been captured before the decision.
- `stale`: the latest eligible snapshot exceeds a freshness limit.
- `invalid`: timestamp or raw/normalized snapshot integrity validation failed.

The report includes request/coverage counts, full-fill coverage, median and
nearest-rank p95 implementation shortfall for estimates with a defined VWAP.

## Important limitations

- These are hypothetical static-book sweeps, not actual exchange fills.
- No queue position, hidden liquidity, cancellations, book movement during
  network latency, market impact, or order rejection model is inferred.
- A public snapshot is not a guaranteed executable quote.
- Fee currency and the account-specific Nobitex fee tier are not verified here.
  Fees must be added as separate documented sensitivity assumptions.
- Results are only meaningful after sufficient real snapshots have been
  collected across the intended research period.

## Python API

From `domains/crypto-trading/reference-implementation`:

```python
from decimal import Decimal
from sj_trader.orderbook_replay import (
    OrderBookDecision,
    replay_orderbook_decisions,
)
from sj_trader.storage import NobitexMarketStore

with NobitexMarketStore("data/nobitex-market.sqlite3") as store:
    report = replay_orderbook_decisions(
        store,
        symbol="BTCIRT",
        decisions=(
            OrderBookDecision(
                decision_time_ms=1766000000000,
                side="buy",
                base_quantity=Decimal("0.001"),
            ),
        ),
        maximum_capture_age_ms=2000,
        maximum_exchange_age_ms=2000,
    )
    print(report)
```

The example timestamp is illustrative; it is not a claim that matching data
exists in the local database. No live order endpoint is called.


## Query scalability

The SQLite store uses a composite index on
`(symbol, captured_at_ms DESC, id DESC)`. Replay asks SQLite for the latest
snapshot captured at or before each distinct decision timestamp, rather than
loading the entire snapshot history into application memory. Repeated decisions
at the same timestamp share one lookup. This preserves the local-capture-time
availability rule while keeping memory use independent of the total historical
snapshot count.
