---
name: quant-research-validation
description: Design and evaluate trading hypotheses with leakage-safe time-series validation, realistic costs and out-of-sample evidence.
version: 1.0.0
status: draft
---

# Quant Research Validation

## Procedure
1. State the economic/market hypothesis and why it could persist after costs.
2. Freeze data definitions, timestamps, symbol, timeframe and evaluation window.
3. Audit missing bars, duplicates, timezone, survivorship and exchange outages.
4. Split chronologically; never randomly shuffle time-series observations.
5. Fit transforms and models only on training data.
6. Use walk-forward evaluation; use purging/embargo where labels overlap.
7. Simulate fees, spread, slippage, latency, partial fills, minimum sizes and rejected orders.
8. Compare against no-trade and simple benchmark strategies.
9. Report net performance, drawdown, exposure, turnover, trade count, tail risk and uncertainty.
10. Run parameter sensitivity and regime stress tests; retain failed experiments.
11. Evaluate once on untouched out-of-sample data.
12. Reject results that rely on look-ahead, unrealistic fills, excessive tuning or fragile parameters.

## Required outputs
- Versioned strategy hypothesis and parameters.
- Data lineage and hashes.
- Reproducible run configuration.
- In-sample, validation and out-of-sample reports.
- Cost assumptions and sensitivity table.
- Known limitations and explicit go/no-go decision.

## Do not use when
- Data is too sparse or unreliable to support the claimed timeframe.
- There is no realistic fee/liquidity model.
- The user requests a guaranteed win rate or guaranteed monthly profit.

## Acceptance tests
Include fixtures that prove the pipeline rejects future-data leakage, random time shuffling, zero-cost assumptions, and train/test contamination.


## Purpose
Evaluate quantitative hypotheses without look-ahead, leakage, unrealistic fills or selection bias.

## Workflow
Freeze data and experiment configuration; use chronological splits; compare to passive and no-trade baselines; preserve failed experiments; keep final holdout untouched.

## Validation
Tests must reject shuffled time series, future leakage, train/test contamination and zero-cost assumptions.

This skill grants no order authority and cannot enable live trading.
