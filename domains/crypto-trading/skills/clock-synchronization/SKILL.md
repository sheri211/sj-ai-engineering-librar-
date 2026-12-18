---
name: clock-synchronization
description: Monitor system clock accuracy and UTC timestamp integrity for market data, research decisions and audit trails.
version: 1.0.0
status: draft
---
# Clock Synchronization

## Purpose
Protect event ordering and freshness checks from local clock drift and timezone errors.

## Workflow
1. Store all internal timestamps in UTC and retain source timezone metadata where relevant.
2. Distinguish exchange event time, local receive time and processing time.
3. Monitor Windows time-service synchronization state and measured offset where available.
4. Define maximum tolerated drift for data ingestion, freshness and audit ordering.
5. Flag negative latency, future timestamps and abrupt clock jumps.
6. Pause time-sensitive decisions when drift exceeds policy.
7. Never rewrite historical timestamps to hide a clock problem.

## Validation
Tests simulate positive/negative drift, DST transitions, clock rollback and future events. Excessive drift blocks time-sensitive strategy decisions. This skill grants no order authority and cannot enable live trading.
