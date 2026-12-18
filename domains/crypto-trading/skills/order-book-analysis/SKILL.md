---
name: order-book-analysis
description: Build causally correct order-book features and evaluate their predictive value without confusing snapshots with fills.
version: 1.0.0
status: draft
---
# Order Book Analysis

## Purpose
Specify safe order-book feature extraction for Nobitex BTCIRT research without assuming that snapshot imbalance predicts profitable execution.

## Workflow
1. Record snapshot event time, local receive time, sequence/update identifiers where documented, symbol and source endpoint.
2. Reject snapshots with invalid levels, non-positive prices, negative sizes, crossed books or stale timestamps.
3. Compute best bid/ask, mid, spread, depth within explicit basis-point bands and size-weighted imbalance.
4. Align features to decision time; never use a snapshot received after the strategy decision.
5. Avoid treating REST snapshots as a lossless order-book event stream.
6. Measure feature stability across sampling frequencies and liquidity regimes.
7. Test predictive value against simple baselines after fees, spread, slippage and latency.
8. Mark the feature unavailable if sequence continuity or source semantics are not documented.

## Validation
- Unit tests cover sorting, duplicate price levels, zero quantity, crossed books and Decimal precision.
- Time-alignment tests reject future snapshots and excessive receive delay.
- Backtests use next executable bar/quote assumptions, not guaranteed queue position.
- Feature performance must be reported out-of-sample and by regime.


This skill grants no order authority and cannot enable live trading.
