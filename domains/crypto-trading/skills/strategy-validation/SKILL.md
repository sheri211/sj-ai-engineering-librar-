---
name: strategy-validation
description: Evaluate trading strategy robustness, prevent overfitting and produce reproducible research reports.
---

# Strategy Validation

## Procedure
1. Freeze hypothesis, market, timeframe, data version and evaluation plan before tuning.
2. Use chronological splits and walk-forward testing.
3. Prevent look-ahead, label leakage, survivorship bias and parameter selection on test data.
4. Include exchange fees, spread, slippage, latency, partial fills, minimum order and rejected orders.
5. Compare against cash/no-trade and appropriate passive benchmarks.
6. Report net return, volatility, max drawdown, turnover, exposure, trade count, win/loss distribution, tail risk, fees and uncertainty.
7. Run parameter sensitivity, Monte Carlo trade-order reshuffling where valid, and regime stress tests.
8. Preserve failed experiments and configuration hashes.
9. Evaluate on untouched out-of-sample data once.
10. Classify result as reject, research-only, paper candidate or eligible for further review; never automatically promote to live.

## Acceptance
Test suite detects random time shuffling, future leakage, zero-cost assumptions, test-set tuning and insufficient sample size.
