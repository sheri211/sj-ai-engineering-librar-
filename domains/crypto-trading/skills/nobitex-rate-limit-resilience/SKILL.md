---
name: nobitex-rate-limit-resilience
description: Apply documented Nobitex API rate limits, bounded backoff, request budgets and safe recovery for read-only adapters.
version: 1.0.0
status: draft
---
# Nobitex Rate Limit Resilience

## Purpose
Protect the Nobitex adapter from request storms and distinguish rate limiting from authentication, validation and service failures.

## Workflow
1. Read current official endpoint-specific limits and record source URL, date and endpoint.
2. Maintain per-endpoint request budgets and conservative pacing below published limits.
3. On 429, honor Retry-After when supplied; otherwise use bounded exponential backoff with jitter.
4. Do not retry malformed requests, permission failures or other non-transient 4xx responses automatically.
5. For read-only GET requests, bound retries and stop after a configured deadline.
6. For any future order-creation request, never blindly retry after timeout; reconcile state first.
7. Expose rate-limit counters, wait duration and last success time without logging credentials.
8. Add circuit breaking when service errors persist and allow controlled recovery probes.

## Validation
- Mocked 429 sequences prove Retry-After and bounded retry behavior.
- Tests verify no busy loop, no unbounded retry and no duplicate mutation.
- 401/403/400 errors are not retried as transient failures.
- Request budget tests stay below documented limits.


This skill grants no order authority and cannot enable live trading.
