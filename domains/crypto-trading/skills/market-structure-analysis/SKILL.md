---
name: market-structure-analysis
description: Causal market-structure analysis covering confirmed swings, HH/HL/LH/LL, BOS, CHoCH, liquidity sweeps and price zones.
version: 1.0.0
status: draft
---

# Market Structure Analysis

## Purpose

Define a reproducible, point-in-time method for describing trend structure and key price zones. This is a research feature layer, not a standalone strategy or an order permission.

## Workflow

1. Validate OHLC candles whose timestamp_ms is the interval start; require the declared interval and contiguous bars.
2. Detect swing highs/lows using a frozen left/right confirmation window.
3. Timestamp pivot availability at confirmation_bar_start + interval_ms, only after all right-side confirmation candles have closed.
4. Compare confirmed highs and lows to classify HH, LH, HL and LL.
5. Detect Break of Structure only on a completed close beyond a confirmed swing level.
6. Detect Change of Character only when a confirmed break opposes the prior structural bias.
7. Detect liquidity sweeps as wick excursions beyond a confirmed level that close back inside.
8. Construct support/resistance zones with an explicit, versioned buffer.
9. Revalidate each definition across timeframes and volatility/liquidity regimes.

## Definitions

- Swing high: a candle high strictly greater than all highs in the configured left and right windows.
- Swing low: a candle low strictly lower than all lows in the configured left and right windows.
- HH/LH: a confirmed swing high above/below the previous confirmed swing high.
- HL/LL: a confirmed swing low above/below the previous confirmed swing low.
- BOS: a completed close beyond the latest confirmed swing in the direction of the current/initial break.
- CHoCH: the first confirmed break against an established structural bias. It is an alert, not an automatic reversal.
- Liquidity sweep high: price trades above a confirmed swing high but closes at/below that level.
- Liquidity sweep low: price trades below a confirmed swing low but closes at/above that level.
- Support/resistance zone: a pivot-centered interval using an explicitly declared buffer. It is a zone, not an exact level.

## Causality and anti-look-ahead

Stored candle timestamps are interval starts. A pivot at bar i with right_bars=N is not available until the confirmation bar's exclusive end (start_ms + interval_ms). Store the pivot origin start time and the confirmation close/availability time separately. Both analysis functions require an explicit interval and reject gaps rather than treating missing bars as adjacent. Backtests and live inference must use confirmation time, never pivot origin time, as the earliest decision availability.

Only completed bars may create BOS, CHoCH or sweep events. Never promote a wick-only excursion to BOS. A sweep must close back inside the prior confirmed level. Equal highs/lows are not silently resolved by arbitrary tie-breaking; the initial reference engine uses strict comparisons and ignores ties.

## Multi-timeframe use

- Higher timeframe: establish regime and major swing structure.
- Setup timeframe: identify zones and structure transition.
- Entry timeframe: refine timing after higher-timeframe alignment.
- All bars must be UTC-aligned and complete. Partial candles must not leak into decisions.
- Conflicting timeframe structure should reduce confidence or cause abstention.

## Validation

- Unit tests cover pivot confirmation delay, strict equal-level handling, zones, sweeps, close-confirmed BOS and invalid inputs.
- Integration tests must prove point-in-time availability across resampling and walk-forward folds.
- Evaluate incremental predictive value beyond trend/volatility baselines; report coverage and confidence intervals.
- Test sensitivity to left/right windows and zone buffers only inside training folds.
- Include spread, fees, slippage, latency and next-available execution price in economic evaluation.
- Report results by market regime and timeframe; reject unstable definitions.

## Implementation boundary

The reference module `sj_trader.market_structure` currently implements causal swing points, swing comparisons, BOS/CHoCH labels, wick-and-close liquidity sweep events and pivot-centered zones. It emits descriptive events only. It does not infer institutional intent, actual resting liquidity, stop placement, probability, profitability or trade authorization.

## Sources

- CMT Association, CMT Program Guide, Level II, Chart Pattern Analysis and Technical Analysis of Trends.
- Lo, Mamaysky & Wang (2000), “Foundations of Technical Analysis: Computational Algorithms, Statistical Inference, and Empirical Implementation,” Journal of Finance, DOI 10.1111/0022-1082.00265.
- Anghel (2021), “A reality check on trading rule performance in the cryptocurrency market,” Finance Research Letters 39, DOI 10.1016/j.frl.2020.101655.
- Deprez & Frömmel (2024), “Are simple technical trading rules profitable in bitcoin markets?”, International Review of Economics & Finance 93, DOI 10.1016/j.iref.2024.05.003.

## Safety boundary

This skill is reference guidance only. It cannot grant credentials, network permissions, order authority, or override RiskGuard. Unknown, stale, incomplete or conflicting data must cause abstention.
