# Nobitex Integration Notes

Research snapshot: 2026-12-18. The official documentation is the sole authority; re-check it immediately before implementation and release.

## Primary sources
- API documentation: https://apidocs.nobitex.ir/
- Official docs repository: https://github.com/nobitex/docs-api
- Auth section: https://github.com/nobitex/docs-api/blob/master/source/includes/_auth.md
- WebSocket section: https://github.com/nobitex/docs-api/blob/master/source/includes/_websocket.md

## Current facts observed in official/public exchange material
- API v2 base domain is documented as `https://apiv2.nobitex.ir`.
- WebSocket endpoint currently documented in WebSocket material is `wss://ws.nobitex.ir/connection/websocket`; verify against current docs before coding.
- API Key management is available in the user panel and supports configurable permissions, IP restrictions and expiry according to Nobitex API announcements. Configure minimum required permissions; disable withdrawal permission.
- Private WebSocket channels require a WebSocket token and authentication details; token acquisition is separate from ordinary public market-data subscription.
- Official API docs repository is Apache-2.0; this licenses the documentation repository, not Nobitex service use or third-party SDKs.

## Germany / IP caveat
Do not rely on the older assumption that all access requires an Iran IP. Current API-key support and IP allow-list functionality have changed the integration picture. Whether a Germany-hosted client is permitted depends on current exchange policy, account eligibility, API-key restrictions and endpoint behavior. Verify with a harmless authenticated read-only request from the actual deployment network. Do not use VPN/proxy to evade exchange restrictions.

## Integration checklist
- [ ] Read current auth and API-key docs.
- [ ] Create a dedicated key with only read + spot trade scopes actually needed.
- [ ] Set expiry and IP allow-list if supported and operationally appropriate.
- [ ] Never enable withdrawals.
- [ ] Confirm key scope for balances, market data, order placement, cancellation, order status and trade history.
- [ ] Verify request signing/headers, timestamp rules and error codes.
- [ ] Verify rate limits and Retry-After behavior.
- [ ] Verify symbol precision, min/max quantities, market status and fees.
- [ ] Verify WebSocket URL, token lifecycle, heartbeat, reconnect and private channel naming.
- [ ] Contract-test all documented responses with sanitized fixtures.
- [ ] Run read-only integration tests before paper; never place a real order as a connectivity probe.

## Open blockers
- Exact current permissions/scopes for each endpoint must be mapped from current docs.
- Germany network/account eligibility must be verified, not inferred.
- Nobitex testnet availability and parity must be verified; do not assume production-like simulation.
