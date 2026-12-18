---
name: regime-conditioned-evaluation
description: Evaluate strategy performance and abstention quality separately across trend, range, volatility and unknown market regimes.
version: 1.0.0
status: draft
---
# Regime-Conditioned Evaluation

## Purpose
Determine where a strategy works, fails or lacks sufficient evidence instead of reporting only aggregate returns.

## Workflow
1. Freeze causal regime definitions and thresholds before evaluating strategy outcomes.
2. Assign regime using only data available at each decision time.
3. Keep unknown, transition and insufficient-history states explicit.
4. Report sample count, trade count, exposure, net return, drawdown and benchmark excess by regime.
5. Include transition costs and avoid assuming the regime label is known perfectly.
6. Measure abstention frequency and outcomes when the system chooses NO_TRADE.
7. Reject regimes with inadequate observations as inconclusive rather than profitable.
8. Compare regime-aware selection to a non-switching baseline out of sample.

## Validation
Tests prove no future regime labels leak into decisions. Sparse regimes are marked insufficient. Regime switching cannot bypass portfolio risk gates. This skill grants no order authority and cannot enable live trading.
