# Nobitex Public Market Data Adapter

Status: implemented as a read-only reference adapter; not yet validated against a live Nobitex response from the user's network.

## Official contract used
- Base URL: `https://apiv2.nobitex.ir`.
- Order book: `GET /v3/orderbook/{SYMBOL}`; public, no token; response includes `status`, millisecond `lastUpdate`, `lastTradePrice`, `bids` and `asks`.
- Recent trades: `GET /v2/trades/{SYMBOL}`; public, no token; response includes `status` and `trades` with millisecond `time`, decimal-string `price`, `volume`, and `type`.
- Official documentation recommends at least 1–10 seconds between repeated order-book polling requests because sub-second calls may return cached data. A shared market-data source should serve concurrent consumers.

Sources:
- https://github.com/nobitex/docs-api/blob/master/source/includes/_market_data.md
- https://apidocs.nobitex.ir/

## Adapter guarantees
- HTTPS only; bounded request timeout; explicit User-Agent.
- GET-only transport; no authentication, order, cancel, transfer or withdrawal method exists in this module.
- Decimal strings are parsed as `Decimal`; binary floats are not used for financial values.
- Validates symbol syntax, response status, timestamps, side labels, positive prices/quantities and book ordering.
- Transport is injectable so tests do not need network access.

## Deliberate limitations
- No automatic retry/polling loop; callers must implement a central rate limiter and obey exchange guidance.
- No claim that the user's Germany network/account is eligible. A live read-only connectivity test must be run from the intended Windows network and comply with Nobitex policy.
- No market order, private endpoint, API Key signing or live execution is implemented.
- This parser is a defensive baseline, not a guarantee that every future response variation is supported. Preserve sanitized response fixtures and contract-test any schema change.
