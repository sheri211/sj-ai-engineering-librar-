---
name: nobitex-websocket-streaming
description: Design documented Nobitex WebSocket subscriptions, reconnect, heartbeat, snapshot recovery and event-time integrity.
version: 1.0.0
status: draft
---
# Nobitex WebSocket Streaming

## Purpose
Specify reliable real-time public market-data streaming for SJ Trader without assuming undocumented Nobitex message semantics.

## Workflow
1. Confirm current official WebSocket URL, authentication requirements, channel names, payload schemas, heartbeat and subscription limits.
2. Keep public market streams separate from authenticated private account streams.
3. Validate every message schema, symbol, event timestamp and sequence field where documented.
4. Detect disconnects, heartbeat loss, duplicate/out-of-order messages and sequence gaps.
5. Reconnect with bounded exponential backoff and jitter; resubscribe only after connection state is confirmed.
6. Rebuild state from an authoritative snapshot when sequence continuity is lost.
7. Record local receive time separately from exchange event time.
8. Fall back to REST only under documented request budgets and freshness thresholds.

## Validation
Fault tests cover disconnect, reconnect, missing heartbeat, duplicate events, sequence gaps and malformed messages. No undocumented sequence guarantee may be assumed. This skill grants no order authority and cannot enable live trading.
