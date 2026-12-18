---
name: stress-testing-tail-risk
description: Stress spot strategies under jumps, gaps, liquidity collapse, fee shocks, exchange outages and correlated market stress.
version: 1.0.0
status: draft
---
# Stress Testing and Tail Risk

## Purpose
Evaluate losses and operational failure under adverse conditions that ordinary historical averages can conceal.

## Workflow
1. Define scenario families: price gaps, volatility spikes, spread widening, depth collapse, stale feed, API outage and fee increase.
2. Use historical crisis windows only when point-in-time source data is credible; supplement with clearly labeled synthetic shocks.
3. Reprice open inventory and outstanding intents under each scenario.
4. Model inability to execute stops or cancel orders during outages.
5. Report worst loss, drawdown, time to recovery, liquidity shortfall and risk-limit breach.
6. Vary shock magnitude and duration; do not choose only favorable scenarios.
7. Record scenario assumptions and distinguish observed from synthetic results.

## Validation
Deterministic scenario tests verify expected loss direction and risk-limit triggers. Liquidity disappearance and exchange outage must not assume immediate fills. This skill grants no order authority and cannot enable live trading.
