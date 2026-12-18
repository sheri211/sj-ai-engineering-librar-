---
name: robustness-analysis
description: Evaluate whether strategy results survive parameter, cost, latency, regime and sample perturbations.
version: 1.0.0
status: draft
---

# Robustness Analysis

## Purpose
Evaluate whether strategy results survive parameter, cost, latency, regime and sample perturbations.

## Scope
Backtesting and quantitative research for SJ Trader BTCIRT spot. This skill defines an evidence standard and does not claim that a profitable strategy exists.

## Required inputs
- Frozen dataset and provenance manifest.
- Strategy code revision, parameters and experiment history.
- Fee, spread, slippage and latency assumptions.
- Chronological folds and untouched final holdout.

## Workflow
1. Freeze code, data and configuration hashes.
2. Evaluate neighboring parameter values rather than selecting only the best point.
3. Stress fees, spread, slippage, delayed signals, missed fills and liquidity constraints.
4. Segment results by market regime and fold; disclose sample adequacy.
5. Compare against Buy & Hold and cash/no-trade under aligned costs and timing.
6. Report distributions, uncertainty and failure regions, not only the best metric.

## Failure handling
- If data coverage, costs or fill assumptions are inadequate, mark results ineligible.
- Do not use the final holdout to select parameters.
- Do not hide losing folds or failed experiments.

## Validation
- Test a stable synthetic strategy and a deliberately brittle strategy.
- Apply parameter perturbations, fee shocks, signal delay and regime changes.
- Confirm brittle strategy degrades and the report preserves all trials.
- Ensure ranking gates reject insufficient folds/trades or incomplete data.

## Sources and evidence
- Python documentation: https://docs.python.org/3/
- Nobitex official documentation for market-specific fees and contract: https://apidocs.nobitex.ir/
- Research sources and exact versions must be recorded in the experiment manifest.

## Safety boundary
This skill grants no order authority and cannot enable live trading. Research results are not a promise of profit or permission to trade. Spot-only scope excludes margin, leverage, futures, shorting, borrowing, withdrawal and transfer.
