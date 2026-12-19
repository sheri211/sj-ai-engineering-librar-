# Nobitex order-book depth cost engine

## What is implemented

- `market_data.py` already provides a read-only public client for the documented current order-book endpoint `GET /v3/orderbook/{symbol}`.
- `orderbook_cost.py` includes `estimate_stored_snapshot_cost`, which reconstructs the saved depth, reparses the retained raw payload, and rejects any mismatch before estimating cost. It also sweeps visible asks for a hypothetical buy and visible bids for a hypothetical sell. It calculates filled/unfilled base quantity, quote notional, VWAP, midpoint-relative implementation shortfall, and snapshot age using `Decimal` arithmetic.
- The estimator rejects stale/future snapshots and never extrapolates beyond visible depth. Insufficient liquidity is reported as an unfilled remainder.
- SQLite schema v4 stores raw book payloads, exchange update time, local capture time, and each visible bid/ask level. Exact payload repeats at different capture times remain separate observations; same payload and same capture timestamp are idempotent.
- `scripts/capture_nobitex_orderbook.py` collects forward-in-time BTCIRT snapshots. It is read-only and uses a conservative minimum polling interval of five seconds.

## Windows usage

From the repository's `domains/crypto-trading/reference-implementation` directory:

```powershell
python .\scripts\capture_nobitex_orderbook.py --database .\data\nobitex-market.sqlite3 --duration-seconds 3600 --interval-seconds 10
```

The database is created locally. Do not commit it; it contains market observations and may become large.

## Important limits

- The public current-book endpoint is not a historical order-book archive. This collector cannot retrieve past depth. Historical depth coverage begins only when collection starts.
- Snapshot VWAP is a static visible-liquidity sweep, not a replay of a real order. It does not model queue priority, hidden liquidity, cancellations, book movement during network latency, market impact, or the probability that displayed orders remain available.
- A snapshot is not a fill guarantee. The estimator must not be used as evidence of achievable live execution.
- Snapshot data is not yet connected to the strategy backtest's fill engine. The cost sensitivity engine still uses explicit fee/spread/slippage scenarios; these depth snapshots are an additional measurement dataset.
- Fees remain unverified against the account's current Nobitex fee tier.
- No credentials, private endpoints, orders, transfers, or withdrawals are used.

## Validation

Automated tests cover multi-level buy/sell sweeps, VWAP and shortfall arithmetic, insufficient depth, stale/future snapshots, invalid quantities, estimates from persisted integrity-checked snapshots, persistence, replay idempotency, and schema migration.