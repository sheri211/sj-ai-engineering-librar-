---
name: professional-strategy-research
description: Select, specify, compare and validate systematic trading strategies by market regime without overfitting or bypassing risk controls.
version: 1.0.0
status: draft
---

# Professional Strategy Research

## Objective
Turn a strategy idea into a falsifiable, reproducible research candidate. Never assume that a popular strategy is profitable or universally suitable.

## Required workflow

1. **Define the market:** exchange, spot instrument, timeframe, session assumptions, fees, minimum order, tick/step sizes and data coverage.
2. **State the hypothesis:** explain the proposed source of edge and why it may persist after costs.
3. **Choose the regime:** trend, range, volatility compression/expansion, thin liquidity, event shock or unknown.
4. **Specify signals exactly:** formula, lookback, candle-close/real-time availability, warm-up, missing values and invalidation.
5. **Specify execution:** next executable price, order type, spread, fees, slippage, partial fills, latency and rejection behavior.
6. **Specify risk:** max notional, inventory, loss limit, stop/invalidation, time stop and kill conditions.
7. **Pre-register evaluation:** data version, chronological splits, metrics, baseline, sample requirements and parameter search budget.
8. **Test:** unit tests, deterministic backtest, walk-forward, untouched holdout, sensitivity, regime stress and paper forward test.
9. **Report:** net results, uncertainty, coverage, costs, drawdown, tail risk, failures and limitations.
10. **Decide:** reject, research-only, paper candidate or review candidate. Never promote automatically to live.

## Strategy families to understand

- Trend/time-series momentum.
- Channel/range breakout and volatility breakout.
- Trend pullback/continuation.
- Mean reversion and statistical reversion.
- Volatility forecasting and volatility-targeted sizing.
- Order-book imbalance and trade-flow research.
- Grid/inventory strategies with strict inventory caps.
- Market making and arbitrage (advanced, data/venue-dependent; not in initial release).
- Portfolio allocation, exposure aggregation and drawdown-aware de-risking.

## Regime-aware constraints

- Trend regime: prioritize trend/breakout candidates; challenge mean reversion.
- Range regime: mean reversion may be researched with explicit trend-break protection.
- High volatility: reduce risk and model slippage; do not assume ATR stops guarantee fills.
- Thin liquidity or wide spread: abstain.
- News shock, contradictory information or exchange anomaly: abstain or enter risk-off state.
- Unknown regime: abstain unless a separately validated strategy explicitly supports it.

## Anti-patterns (reject by default)

- Martingale, loss chasing, unbounded DCA or geometric grid escalation.
- Using future candle values, revised data unavailable at decision time, or same-close fills without proof.
- Optimizing thousands of variants and reporting only the winner.
- Ignoring fees, spread, slippage, partial fills, rejected orders or market impact.
- Treating win rate or a claimed 70% hit rate as proof of profitability.
- Letting an LLM directly create or submit exchange orders.
- Enabling a strategy in regimes where it has not been validated.

## Acceptance checklist

- [ ] Hypothesis and rules are deterministic and versioned.
- [ ] Inputs are timestamped, provenance-tracked and available at decision time.
- [ ] Unit tests cover boundary conditions and indicator warm-up.
- [ ] Look-ahead and leakage checks pass.
- [ ] Costs and realistic fill assumptions are included.
- [ ] Out-of-sample and walk-forward results beat relevant baselines after costs.
- [ ] Results are reported by regime with uncertainty and coverage.
- [ ] Risk limits and NO_TRADE conditions are explicit.
- [ ] Paper trading is stable and reconciled.
- [ ] Live mode remains disabled pending separate human approval.

## Output contract

Return a structured research report with:
- strategy_id, version, instrument, timeframe and regime;
- hypothesis, entry, exit and invalidation rules;
- required data and quality thresholds;
- execution and cost assumptions;
- risk controls;
- evaluation protocol and metrics;
- evidence, limitations and failure modes;
- promotion decision and reasons.

This skill grants no exchange access and no order authority.


## Purpose
Create falsifiable, regime-aware research candidates with realistic costs and explicit abstention rules.

## Validation
Require chronological out-of-sample evidence, robust costs, sample adequacy, risk limits and human review. Research success never authorizes live orders.

This skill grants no order authority and cannot enable live trading.
