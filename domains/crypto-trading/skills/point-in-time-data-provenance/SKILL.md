---
name: point-in-time-data-provenance
description: Preserve point-in-time market and external data provenance to prevent revised-data and timestamp leakage in trading research.
version: 1.0.0
status: draft
---
# Point-in-Time Data Provenance

## Purpose
Ensure each backtest decision uses only information that would have been available at that exact historical time.

## Workflow
1. Store event/publication time, local receive time, source, retrieval time and revision/version metadata separately.
2. Preserve raw payloads and content hashes before normalization.
3. Track corrections and revisions as new records rather than silently overwriting historical values.
4. Define which timestamp controls availability for each data source.
5. Exclude observations received after decision time even if their event timestamp is earlier.
6. Record timezone, clock source and known clock uncertainty.
7. Include provenance references in every dataset manifest and research report.

## Validation
Fixtures detect late-arriving events, revised news, corrected candles and clock skew. Historical replay must reproduce the same point-in-time view. This skill grants no order authority and cannot enable live trading.
