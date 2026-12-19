# Nested BTCIRT ML validation methodology

## Scope

This document describes the research-only nested model-selection path for public Nobitex BTCIRT OHLC data. It does not authorize or enable live orders and does not establish profitability.

## Model selection

Each outer chronological training window evaluates 15 candidates:
- six Softmax configurations;
- three Gaussian Naive Bayes smoothing configurations;
- six shallow CART configurations.

Candidate hyperparameters are scored on an inner chronological validation slice contained entirely inside the outer training window. The selected candidate is then evaluated on the next non-overlapping outer test block. The outer test block is not used for candidate selection.

## Baselines

The selected model is compared with:
- the majority class estimated from the outer training labels;
- an always-flat classifier;
- a simple three-bar momentum direction baseline.

## Robustness gate

A small positive aggregate accuracy difference is not enough to call the nested experiment eligible. For each of the three baselines, the evaluator forms paired per-observation correctness differences:

`selected_correct - baseline_correct`

It then calculates a deterministic moving-block bootstrap lower confidence bound using contiguous blocks of at least 24 observations (or eight times the prediction horizon, whichever is larger), 1,000 resamples, and a one-sided tail probability of 0.05/3 to account conservatively for the three baseline comparisons.

The nested research gate requires the lower bound to be strictly above zero against every baseline, balanced accuracy above the three-class chance level, and at least 60% of outer folds to beat all baselines. This is a conservative screening gate, not a proof of statistical independence: hourly market observations and forward labels can remain serially dependent, and block length sensitivity still needs a dedicated study.

## Separate eligibility layers

- `nested_research_eligible` only describes this nested classifier comparison.
- `research_eligible` additionally depends on the independent outer walk-forward experiment and data-coverage gates.
- `promotion_eligible` remains false while exchange history completeness is not independently certified and execution economics (fees, spread, slippage, liquidity, drawdown and net PnL) have not passed separate validation.

A successful GitHub Actions run means the experiment completed and the report was produced. It does not mean the model passed the eligibility gates.
