# BTCIRT live public trade feed

`sj_trader.live_feed.NobitexLiveTradeFeed` polls the unauthenticated public recent-trades endpoint and persists the exact response payload plus parsed trades through `NobitexMarketStore`.

## Safety and correctness
- BTCIRT only; public read-only endpoint.
- Default minimum poll interval is two seconds; hard lower bound one second.
- Raw payload is retained with SHA-256 provenance and exact-payload idempotency.
- Exchange event time and local receive time are stored separately.
- No account credentials, private endpoints or order methods exist in this component.

## Limits
- This is polling, not a WebSocket stream. It cannot guarantee that no trades were missed between polls.
- The public recent-trades response does not provide a stable trade ID in the current model; overlapping but non-identical windows are not deduplicated.
- A chart built from this feed must be labelled sampled/observed data, not a complete exchange tape.
- For lossless historical candles, use the historical OHLC backfill pipeline and its dataset manifest/coverage checks.
