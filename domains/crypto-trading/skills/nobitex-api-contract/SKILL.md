---
name: nobitex-api-contract
description: Verify and implement Nobitex API integration from official documentation; use when reviewing authentication, market data, balances, orders, WebSocket or rate limits.
version: 1.0.0
status: draft
---

# Nobitex API Contract

## Goal
Implement only endpoints and behaviors confirmed by the current official Nobitex API documentation.

## Procedure
1. Read the official API docs and record the retrieval date and relevant endpoint section.
2. Separate public endpoints from authenticated/private endpoints.
3. Document authentication source, token lifetime, required headers, IP restrictions, 2FA/captcha requirements and revocation behavior.
4. Build typed request/response models from documented schemas; preserve unknown fields safely.
5. Add contract tests using sanitized fixtures and mocked HTTP transport. Clearly label mocks as tests, never as live validation.
6. Add a sandbox/read-only integration probe where the exchange provides a supported safe path.
7. Validate symbol status, tick/step sizes, minimum notional, fee schedule and endpoint rate limits from exchange metadata/docs.
8. For orders, persist intent first; use documented client identifiers/idempotency if available; on timeout reconcile before retrying.
9. Keep withdrawals out of scope and require least-privilege API permissions.
10. Record every unsupported or undocumented behavior as a blocker; do not guess.

## Critical known caveat
The official authentication documentation currently describes profile-issued API tokens as the recommended path and says automated login requires an Iran IP, TOTP and a specific User-Agent. The app must not assume automatic login from a Germany-hosted machine works. Verify whether a profile-issued token authorizes all required private endpoints before designing the credential flow.

## Do not use when
- The source is an unofficial SDK with no comparison against official docs.
- The task assumes undocumented endpoints, hidden parameters or bypassing exchange controls.
- A live order is being used as a connectivity test.

## Acceptance tests
- Authentication headers and token failure states match the official contract.
- No secret appears in logs, exceptions, telemetry or test snapshots.
- Rate-limit responses are handled without tight retry loops.
- Unknown order submission state enters reconciliation, not blind resubmission.
- Contract tests fail on incompatible response changes.


## Purpose
Keep every exchange integration bound to documented Nobitex behavior and verified contract versions.

## Workflow
Use official docs as authority; isolate public and private endpoints; record schema, authentication, rate limits, permissions and unsupported behavior. Do not infer undocumented request fields or retry ambiguous order submissions.

## Validation
Contract fixtures cover success, validation, auth, rate-limit and schema-change responses. A live order is never a connectivity test.

This skill grants no order authority and cannot enable live trading.
