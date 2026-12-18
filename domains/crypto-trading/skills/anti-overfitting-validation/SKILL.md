---
name: anti-overfitting-validation
description: Prevent strategy selection bias, leakage, repeated holdout reuse and false discoveries in systematic trading research.
version: 1.0.0
status: draft
---
# Anti-Overfitting Validation

## Purpose
Protect SJ Trader research from overfitting and data leakage, especially when comparing many strategy variants.

## Workflow
1. Pre-register hypothesis, candidate universe, parameter ranges, metrics and stopping rules before evaluation.
2. Split data chronologically into training, validation and a final untouched holdout.
3. Keep the final holdout inaccessible during strategy and parameter selection.
4. Use walk-forward folds; apply purging and embargo when labels or holding periods overlap.
5. Track every experiment, including failed variants, with immutable config and dataset hashes.
6. Limit parameter search and report the number of trials; account for multiple testing.
7. Run parameter-neighborhood stability, regime stress and cost perturbation analyses.
8. Evaluate once on the final holdout and report uncertainty, sample size and limitations.
9. If the holdout is used to change the strategy, retire it and obtain a new untouched period.

## Validation
- Test fixtures detect shuffled time series, future leakage, overlapping labels and holdout contamination.
- The report records experiment count and selection procedure.
- A single best-performing variant is not accepted without robustness evidence.
- Insufficient trades or folds must result in research-only/ineligible status.


This skill grants no order authority and cannot enable live trading.
