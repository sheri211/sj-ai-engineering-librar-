---
name: execution-cost-modeling
description: Model realistic Nobitex spot fees, spread, slippage, liquidity, latency, partial fills and rejected orders in research.
version: 1.0.0
status: draft
---
# Execution Cost Modeling

## Purpose
Ensure reported strategy returns represent plausible net spot outcomes rather than frictionless theoretical fills.

## Workflow
1. Source fee tiers and market constraints from current official Nobitex documentation/account metadata; record retrieval date.
2. Model maker/taker fees separately only when the order type and actual fee tier are known.
3. Include quoted spread and slippage; avoid double-counting spread if the fill model already uses bid/ask prices.
4. Model market impact using observed depth with conservative haircut and size caps.
5. Include latency and stale-quote risk; reject fills if the quote is no longer valid.
6. Model partial fills, minimum quantity/notional, tick/step precision and insufficient depth.
7. Stress costs at base, adverse and severe scenarios; do not optimize the strategy to one assumed cost.
8. Record every assumption in the report and compare net-of-cost returns to benchmarks.

## Validation
- Tests verify fee arithmetic and prevent spread double-counting.
- Cost monotonicity tests prove worse spread/slippage cannot improve net PnL.
- Partial fill and rejection cases affect inventory and cash correctly.
- Missing fee or precision metadata causes a safe rejection, not a guessed value.


This skill grants no order authority and cannot enable live trading.
