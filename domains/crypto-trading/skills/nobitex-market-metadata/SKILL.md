---
name: nobitex-market-metadata
description: Verify Nobitex market status, supported symbols, tick size, quantity precision, minimums and fee metadata.
version: 1.0.0
status: draft
---
# Nobitex Market Metadata

## Purpose
Ensure BTCIRT calculations and any future order intents conform to current exchange-specific market constraints.

## Workflow
1. Retrieve market metadata from the current official documented endpoint or published official documentation.
2. Record retrieval time, source endpoint, schema version and raw response hash.
3. Verify BTCIRT is active and identify quote/base assets.
4. Validate tick size, quantity step, minimum amount/notional, supported order types and fee assumptions only where explicitly documented.
5. Cache metadata with an expiry and invalidate it after schema changes or stale age.
6. Reject unsupported symbols, inactive markets and quantities that cannot be represented exactly.
7. Never infer precision from observed price digits or round quantities upward.

## Validation
Fixtures cover inactive symbol, changed tick size, missing minimum, malformed metadata and stale cache. Unknown constraints cause fail-closed rejection. This skill grants no order authority and cannot enable live trading.
