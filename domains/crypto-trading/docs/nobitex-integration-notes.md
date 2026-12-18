# Nobitex Integration Notes

Research snapshot: 2026-12-18. Official documentation is authoritative; re-check the live docs immediately before implementation and release.

## Primary sources
- Official API documentation: https://apidocs.nobitex.ir/
- Official docs repository: https://github.com/nobitex/docs-api
- Official auth source: https://github.com/nobitex/docs-api/blob/master/source/includes/_auth.md
- Official spot trading source: https://github.com/nobitex/docs-api/blob/master/source/includes/_market_trade.md
- Official market data source: https://github.com/nobitex/docs-api/blob/master/source/includes/_market_data.md
- API Key guide (linked by Nobitex): https://apidocs.nobitex.ir/api_key/api-key-guide

## Observed official API facts
- Current API base domain documented in official materials: `https://apiv2.nobitex.ir`.
- Public order book example: `GET /v3/orderbook/{SYMBOL}`; docs currently show a 300 requests/minute limit for this endpoint. This is endpoint-specific, not a global rate-limit assumption.
- Public recent trades example: `GET /v2/trades/{SYMBOL}`; docs currently show 60 requests/minute.
- Spot order creation is documented under `POST /market/orders/add`. An accepted order request is not proof of a fill; the response/order state and subsequent fills must be reconciled.
- Official API Key announcements describe configurable permissions, IP restrictions and expiry. The exact current permission names and signing contract must be read from the API Key guide during implementation.
- Current WebSocket endpoint/channel details must be rechecked in the official WebSocket docs at implementation time; do not hard-code older announcement URLs without verification.

## Critical authentication warning
Older API examples use `Authorization: Token ...`. Do not assume that old bearer-token example is the correct authentication path for a newly created API Key. Nobitex API announcements state that API Key requests use a request-signing mechanism and that simply replacing the old token with an API Key is insufficient. The exact canonical message, cryptographic algorithm, key encoding, headers, timestamp/nonce requirements and signature encoding must be copied from the current official API Key guide and covered by deterministic test vectors. Never infer the algorithm from another exchange or an unofficial bot.

## Germany / IP and account eligibility
Do not assume that all API access requires an Iranian IP, and do not assume that access from Germany is permitted. Verify account eligibility and current Nobitex terms directly. Perform a harmless authenticated read-only check from the actual deployment network. Do not use VPN/proxy or other means to evade exchange restrictions. If the exchange rejects or disallows the access, stop and surface the exact reason; do not build a bypass.

## Required API contract mapping
Before coding private integration, map and test:
- API Key creation, permission scopes, expiry, IP allow-list and revocation.
- Authentication/signature algorithm, canonical request construction and encoding.
- Server time and allowed timestamp drift / nonce behavior.
- Account balances and locked/free balance semantics.
- Spot market list, market status, price/quantity precision and min/max sizes.
- Fees and fee currency.
- Order create, query, list, cancel and trade/fill history.
- Client order ID constraints and idempotency behavior.
- Partial fills, cancel/fill race, unknown status and timeout recovery.
- Rate limits by endpoint/user, 429 response and retry guidance.
- WebSocket URL, auth/token lifecycle, heartbeat, reconnect and private order/fill events.

## Integration stages
1. Read-only public market data with schema validation.
2. Dedicated API Key setup by the user; no credential pasted into chat or GitHub.
3. Authenticated read-only balance/order-history tests.
4. Contract tests using sanitized fixtures and mocked transport.
5. Paper simulator; private order endpoints must be unreachable in PAPER mode.
6. Only after all release gates, optional live spot execution with independent user authorization.

## Known uncertainty
- Exact current API Key signing details and scope-to-endpoint mapping require direct verification against the live official API Key guide.
- Germany network/account eligibility requires direct verification under current Nobitex policy.
- Do not assume a Nobitex testnet exists or has production parity.
