# Professional Systematic Trading Strategy Playbook

This playbook translates established systematic-trading practices into testable candidates for SJ Trader. It does not claim that any strategy is universally best or profitable. Strategy selection is conditional on market regime, instrument, data quality, venue microstructure, fees and operational constraints.

## Evidence-led operating principles

1. Preserve capital first; trade only when expected edge exceeds all-in costs and uncertainty.
2. Define a falsifiable hypothesis before coding or parameter search.
3. Prefer simple, interpretable baselines before complex models.
4. Separate signal generation from sizing, risk approval and execution.
5. Use only information available at decision time; timestamp every input.
6. Evaluate out of sample and across regimes; keep a final untouched holdout.
7. Include fees, spread, slippage, latency, partial fills, minimum sizes and rejected orders.
8. Track all experiments, including failed variants; do not cherry-pick.
9. Use abstention / NO TRADE when evidence is weak.
10. Never use martingale, loss-chasing or unbounded averaging down.

## Strategy families and when to investigate them

### A. Time-series momentum / trend following
**Hypothesis:** persistent price movement may continue over a defined horizon.

Candidate signals:
- Price relative to a slow EMA/SMA, with slope confirmation.
- Multi-timeframe alignment (higher timeframe regime, lower timeframe entry).
- ADX or another trend-strength filter.
- ATR-based volatility scaling and trailing invalidation.

Failure modes:
- Sideways chop, whipsaws, sudden reversals, late entries.
- Excessive turnover from short lookbacks.
- Trend filters that react too slowly.

Research controls:
- Compare to buy/hold and no-trade baselines.
- Test long-only spot behavior and cash periods.
- Report performance by trend strength and volatility regime.

### B. Donchian / trading-range breakout
**Hypothesis:** a confirmed break from a prior rolling range can indicate a new directional move.

Candidate signals:
- Close above the prior N-bar high or below the prior N-bar low; exclude the current bar from the reference range.
- Require liquidity and volume confirmation where reliable.
- Use ATR-based stop distance and explicit breakout failure conditions.

Failure modes:
- False breakouts, thin order books, gap/slippage, event spikes.
- Look-ahead if the current candle is included incorrectly in its own threshold.

Research controls:
- Test several pre-registered lookbacks, not an unrestricted parameter sweep.
- Model next-available execution, not same-close fills unless operationally justified.
- Measure breakout follow-through and adverse excursion.

### C. Trend pullback / continuation
**Hypothesis:** in an established trend, a controlled retracement may offer better entry economics than chasing a breakout.

Candidate signals:
- Higher-timeframe trend filter.
- Pullback toward a moving average or prior breakout level.
- Momentum recovery / structure confirmation before entry.
- Invalidation below/above a pre-defined structure level.

Failure modes:
- Mistaking a trend reversal for a pullback.
- Subjective support/resistance; overfitted pattern rules.

### D. Mean reversion
**Hypothesis:** temporary deviations from a stable range or reference value may revert.

Candidate signals:
- Rolling z-score, Bollinger deviation, RSI or VWAP distance.
- Explicit range-regime filter and volatility/liquidity guard.
- Exit toward a pre-defined mean or time stop.

Failure modes:
- Strong trends, structural breaks, news shocks, regime shifts.
- Repeatedly averaging into a losing position.

Hard rule: mean-reversion entries are disabled in strong-trend or abnormal-event regimes unless separately validated. No martingale and no automatic averaging down.

### E. Volatility breakout / volatility targeting
**Hypothesis:** expansion after compression can precede larger movement; risk can be normalized using realized volatility or ATR.

Candidate signals:
- Volatility compression followed by range expansion.
- ATR/realized-volatility-based position sizing.
- Separate forecast of direction from forecast of volatility.

Failure modes:
- Volatility expansion without direction, false breakouts, unstable estimates.

### F. Order-book / trade-flow signals
**Hypothesis:** short-horizon liquidity imbalance and aggressive flow may contain information about immediate price pressure.

Candidate features:
- Multi-level depth imbalance.
- Spread, depth slope, replenishment/depletion and trade intensity.
- Short-horizon realized volatility and estimated market impact.

Failure modes:
- Spoofing-like displayed liquidity, cancellations, feed latency, snapshot staleness.
- Inferring aggressor side without reliable exchange semantics.

Use only when timestamp precision, data continuity and execution latency are adequate. A periodic REST snapshot is not sufficient evidence for high-frequency market making.

### G. Grid / inventory strategies
Grid is an execution/allocation scheme, not a guaranteed edge. It can accumulate inventory in a falling market and repeatedly sell too early in a rising market.

Requirements before any research:
- Hard inventory and capital caps.
- Trend/regime kill switch.
- Explicit fees, spread, grid fill probability and adverse selection.
- No geometric position escalation and no martingale.
- Stress tests for one-way markets and exchange outages.

Not a default strategy for the initial BTCIRT release.

### H. Arbitrage / market making
Cross-venue arbitrage, triangular arbitrage and market making require synchronized executable quotes, fee schedules, depth, inventory, transfer/settlement constraints, latency and partial-fill handling. Apparent price differences are not executable profit.

These are not initial-release candidates. Cross-venue, derivatives, funding-rate and leveraged strategies remain outside the approved spot-only scope.

## Candlestick and price-action layer

Candlestick recognition is a context feature, not a standalone strategy. The dedicated `candlestick-price-action` skill specifies morphology and acceptance tests. The reference code currently detects only the explicitly documented subset; unimplemented textbook patterns must not appear as available application features.

Required interpretation order:
1. Establish higher-timeframe regime from completed candles.
2. Identify confirmed swing structure and nearby support/resistance zones.
3. Locate the candle pattern relative to the structure, not in isolation.
4. Check range/body/wick proportions, relative volume, volatility and liquidity.
5. Wait for close confirmation; use next-available execution price in simulation.
6. Define invalidation and risk before the proposal reaches the independent risk gateway.

### Structure vocabulary
- Uptrend: confirmed sequence of higher swing highs and higher swing lows.
- Downtrend: confirmed sequence of lower swing highs and lower swing lows.
- Range: repeated rejection around bounded zones without a confirmed directional break.
- Break of Structure (BOS): close beyond a previously confirmed swing level plus a pre-registered buffer.
- Change of Character (CHoCH): first confirmed break against the prevailing swing sequence; treat as an alert, not automatic reversal.
- Liquidity sweep: excursion beyond a known swing/range boundary followed by close back inside; it is a descriptive event, not proof of stop hunting.
- Pivot confirmation must be timestamped only after right-side bars close. Historical chart annotation may draw the pivot at its origin, but the live signal availability time is later.

### Candlestick context rules
- Doji: indecision morphology; direction comes from location and subsequent confirmation.
- Hammer / hanging-man geometry: same shape; context after decline vs advance determines label.
- Inverted-hammer / shooting-star geometry: same shape; context determines interpretation.
- Engulfing: compare real-body intervals; for continuous crypto markets do not require session gaps.
- Inside bar: compression; breakout direction is unknown until a valid close beyond its range.
- Outside bar: expansion; close location and follow-through matter.
- Marubozu: directional body dominance; assess whether entry is already extended.
- Three-candle formations require explicit, versioned geometry and no retroactive confirmation.

No single pattern is an independent Meta-Agent vote if it is derived from the same OHLCV stream as RSI, EMA, MACD or other technical indicators. Correlated features must share a source-independence group.

## Strategy selection matrix

| Observed regime | First candidates to research | Usually disable / caution |
|---|---|---|
| Strong directional trend | Trend following, breakout, pullback continuation | Mean reversion, tight grid |
| Sideways stable range | Mean reversion, bounded inventory research | Breakout chasing without confirmation |
| Volatility compression | Breakout watchlist; wait for confirmation | Premature directional entries |
| Volatility expansion | Trend continuation only after liquidity checks; reduced risk | Fixed-size entries, tight stops without volatility adjustment |
| Thin / wide spread | NO TRADE | Market orders, market making |
| News shock / conflicting reports | NO TRADE or strict risk-off | Mean reversion and unconfirmed breakout |
| Exchange/feed anomaly | NO TRADE; data-health incident | All automated entries |

This matrix is a research prioritization guide, not a live rule set.

## Multi-strategy decision architecture

Each strategy emits a typed proposal:
- strategy_id and version;
- symbol, direction and horizon;
- signal timestamp and source-data watermark;
- regime and confidence;
- entry/exit/invalidation logic;
- expected gross edge and estimated all-in costs;
- maximum holding period;
- evidence and known failure modes.

A separate aggregator:
1. Rejects stale or invalid proposals.
2. Detects contradictory signals and correlated duplicate exposure.
3. Compares net expected edge with uncertainty and a conservative threshold.
4. Applies portfolio concentration and cash-reserve constraints.
5. Emits BUY / HOLD / NO_TRADE proposal to the independent risk gateway.

The aggregator cannot submit orders or override the risk gateway.

## Required evaluation report

For every strategy and parameter set, record:
- Data source/version, symbol, timeframe and date range.
- Hypothesis and parameters frozen before evaluation.
- Number of signals/trades and exposure/coverage.
- Gross and net returns after fees, spread and slippage.
- Expectancy, profit factor, Sharpe/Sortino with stated assumptions, max drawdown and tail loss.
- Win rate plus average win/loss; win rate alone is insufficient.
- Turnover, holding time, missed/partial/rejected fills and capacity assumptions.
- Performance by regime and walk-forward fold.
- Baseline comparison and confidence intervals.
- Sensitivity to costs, latency, parameter perturbation and trade ordering.
- Explicit limitations and promotion decision: reject, research-only, paper candidate, or review candidate.

## Initial research priority for Nobitex BTCIRT spot

1. Data-quality and cost model before any strategy ranking.
2. Trend filter + Donchian breakout baseline.
3. Trend pullback baseline.
4. Range-filtered mean-reversion baseline.
5. Volatility regime and risk sizing.
6. Signal combination only after individual strategies have independent out-of-sample results.
7. Order-book research only after sufficient depth/time-series quality is established.

No strategy is promoted because it is popular, profitable in a public screenshot, or highly ranked on a parameter search. It must pass SJ's own reproducible evaluation and paper-trading gates.

## References

- Freqtrade strategy quickstart and dry-run guidance: https://www.freqtrade.io/en/stable/strategy-101/
- Freqtrade backtesting and fee assumptions: https://www.freqtrade.io/en/stable/backtesting/
- Freqtrade look-ahead analysis: https://www.freqtrade.io/en/stable/lookahead-analysis/
- Hummingbot strategy documentation: https://hummingbot.org/docs/
- Hummingbot FAQ on market-making and arbitrage bot types: https://hummingbot.org/faq/
- Anghel (2021), *A reality check on trading rule performance in the cryptocurrency market*: https://ideas.repec.org/a/eee/finlet/v39y2021ics1544612320304414.html
- Deprez & Frömmel (2024), *Are simple technical trading rules profitable in bitcoin markets?*: https://doi.org/10.1016/j.iref.2024.05.003
- Gerritsen et al. (2020), *The profitability of technical trading rules in the Bitcoin market*: https://ideas.repec.org/a/eee/finlet/v34y2020ics1544612319303770.html

Research findings are sample- and period-dependent. They do not establish that the same rules will work on BTCIRT or on Nobitex after current fees and execution costs.
