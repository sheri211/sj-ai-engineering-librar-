---
name: dataset-audit-reproducibility
description: Audit historical BTCIRT datasets for coverage, gaps, integrity, provenance, duplicates and reproducible fingerprints.
version: 1.0.0
status: draft
---
# Dataset Audit and Reproducibility

## Purpose
Provide an auditable go/no-go assessment before any strategy ranking is trusted.

## Workflow
1. Verify requested range, interval, timezone and source endpoint.
2. Recompute candle count, expected slots, coverage, gap ranges and timestamp alignment.
3. Validate OHLC relationships, positive prices, non-negative volume and duplicate timestamps.
4. Recompute raw payload and canonical dataset hashes.
5. Verify raw-batch provenance and manifest consistency.
6. Detect stale final bars, incomplete candles and conflicting duplicate observations.
7. Report observed completeness separately from exchange-certified completeness.
8. Block ranking when critical gaps, low coverage or inconsistent hashes exceed configured thresholds.

## Validation
Corruption, missing bars, duplicate bars, tampered manifests and partial backfills are detected. The audit never fills gaps with invented prices. This skill grants no order authority and cannot enable live trading.
