---
name: candlestick-price-action
description: Detect and interpret candlestick morphology and price-action patterns with context, confirmation, causal timestamps and empirical validation.
version: 1.0.0
status: draft
---

# Candlestick and Price Action Analysis

## Purpose

This skill converts candle geometry and price-action context into deterministic, testable research features. It must not be interpreted as a standalone trading system.

## Workflow

1. Treat Candle.timestamp_ms as interval start; require explicit interval_ms, strictly contiguous bars, and completed-bar availability.
2. Calculate candle anatomy with Decimal ratios.
3. Detect only versioned, explicitly specified patterns.
4. Attach higher-timeframe regime, confirmed structure, location, volume, volatility and liquidity context separately.
5. Require close confirmation and next-available execution simulation.
6. Evaluate chronologically with costs, baselines, coverage and uncertainty.
7. Abstain on stale, incomplete or contradictory inputs.

## Objective and boundary

Provide a precise, reproducible vocabulary for candle anatomy, single/multi-candle formations and price-action context. A pattern is an observation, not a probability guarantee, buy/sell instruction or evidence of edge. The skill grants no exchange access or order authority.

Initial instrument scope is Nobitex BTCIRT Spot. Rules must be revalidated for each symbol, timeframe, exchange and market regime.

## Candle anatomy

For each completed OHLC candle define:

- Range = High - Low.
- Real body = abs(Close - Open).
- Upper shadow = High - max(Open, Close).
- Lower shadow = min(Open, Close) - Low.
- Body fraction = body / range.
- Upper/lower shadow fractions = corresponding shadow / range.
- Close location value (CLV) = ((Close-Low) - (High-Close)) / range, in [-1,+1].

A pattern's availability timestamp is the current candle's exclusive end (timestamp_ms + interval_ms); a zero-range candle has undefined proportions and must not be assigned a shape. All ratios must be scale invariant. Use Decimal arithmetic for financial price inputs.

## Pattern taxonomy and deterministic definitions

Thresholds below are explicit starting conventions for research, not universal textbook constants. Version and freeze them before evaluation.

### Single-candle morphology
- Doji: body fraction <= 0.10. Neutral by itself; context and following confirmation matter.
- Long-lower-shadow small-body geometry: body fraction <= 0.35, lower shadow >= max(2 × body, 55% of range), upper shadow <= 15% of range. Label as hammer after a decline or hanging man after an advance; the detector must not guess context.
- Long-upper-shadow small-body geometry: body fraction <= 0.35, upper shadow >= max(2 × body, 55% of range), lower shadow <= 15%. Context after decline may be called inverted hammer; context after advance may be shooting star. The detector emits one neutral geometry feature, not two opposing labels.
- Bullish/bearish marubozu: body fraction >= 0.90, matching candle direction, both shadows <= 5% of range.
- Spinning top: small body and meaningful shadows on both sides; keep separate from doji and do not infer direction.
- Long-legged doji, dragonfly doji and gravestone doji are doji subtypes distinguished by shadow geometry; require a non-zero range.

### Two-candle formations
- Bullish engulfing: prior real body bearish; current body bullish and fully covers prior real-body interval. Continuous crypto markets do not require a session gap.
- Bearish engulfing: inverse conditions.
- Harami: current real body lies inside prior real body and is materially smaller; direction depends on prior candle and context. It is not automatically a reversal.
- Piercing line / dark cloud cover: define body penetration as a fraction of prior real body; require a prior directional move and explicit threshold.
- Tweezer top/bottom: highs/lows within a pre-registered tolerance (prefer ATR-normalized tolerance); require later confirmation.
- Inside bar: current high < prior high and current low > prior low. It signals compression, not direction.
- Outside bar: current high > prior high and current low < prior low. Direction requires close location and context.

### Three-candle and continuation formations
Research separately: morning/evening star, three white soldiers, three black crows, three inside up/down, three outside up/down, rising/falling three methods, and abandoned baby. Each requires explicit geometric rules, tolerance, trend context and confirmation timing. Never infer textbook labels from loose visual resemblance.

## Context hierarchy (required before interpreting a pattern)

1. Higher-timeframe regime: trend/range/transition/unknown, calculated from completed bars only.
2. Market structure: confirmed swing highs/lows; higher highs/higher lows or lower highs/lower lows; breaks of structure only after close beyond a confirmed level and any pre-registered buffer.
3. Location: prior swing zone, range boundary, VWAP/value area or liquidity zone. Treat support/resistance as zones with uncertainty, not exact magical prices.
4. Volatility: ATR/realized volatility and whether candle range is ordinary or exceptional.
5. Volume and liquidity: relative volume, spread, visible depth and data freshness. Volume confirmation must be exchange-specific and sourced.
6. Trigger: pattern completion/close and a separate next-available execution price. Do not assume a fill at the signal candle close.
7. Invalidation: structural level plus volatility-aware buffer, time stop and explicit maximum risk.

A reversal candle in the middle of a range is lower-context evidence than the same shape at a well-defined range boundary after a confirmed failed break. A breakout wick that closes back inside the range is not a confirmed breakout.

## Multi-timeframe protocol

- Higher timeframe establishes regime and major structure.
- Setup timeframe identifies location and pattern.
- Entry timeframe refines timing only after higher-timeframe alignment.
- All bars must be aligned by UTC end time and completed status; no partial higher-timeframe candle may leak into a lower-timeframe decision. Convert stored start times to availability using the declared interval. Convert stored start times to availability using the declared interval.
- Record each feature's source timestamp and availability watermark.
- Conflicting timeframes reduce confidence or cause NO_TRADE; do not average contradictory labels into false certainty.

## Required anti-pattern controls

- No pattern may independently submit or authorize an order.
- No look-ahead: pivot highs/lows become known only after the configured right-side confirmation bars have closed.
- Do not use future candles to label an earlier signal as if it were known then.
- No repainting indicators or retroactive pattern confirmation in live decisions.
- Avoid counting overlapping/correlated patterns as independent votes.
- Do not optimize dozens of thresholds on one sample and report only the winner.
- Include fees, spread, slippage, latency, partial fills, minimum notional and market impact.
- No martingale, loss chasing, unbounded averaging down or leverage.

## Validation

- Unit tests cover every implemented pattern, invalid OHLC input, zero-range candles, duplicate timestamps, multi-candle indexing and direction labels.
- Integration tests prove only completed candles are consumed and all multi-timeframe features are point-in-time aligned.
- Walk-forward tests use frozen definitions, no look-ahead, transaction costs and an untouched holdout.
- No skill is promoted to validated until the application behavior and negative cases pass CI.

## Research and acceptance protocol

1. Freeze pattern definitions and parameter ranges before testing.
2. Test each pattern alone, then with context filters; report incremental value over context-only baseline.
3. Use chronological nested walk-forward, purge/embargo overlapping labels where required, and retain an untouched final holdout.
4. Report sample count, prevalence, precision, recall, balanced accuracy, calibration, conditional forward-return distribution and confidence intervals.
5. Report results by timeframe, volatility regime, trend/range regime and liquidity regime.
6. Use multiple-testing controls (e.g. stepwise SPA / false-discovery procedures) when comparing many patterns.
7. Evaluate net executable PnL separately from direction classification; include cost sensitivity and realistic next-bar execution.
8. Paper forward-test before any release review. A 70% hit-rate target is an acceptance goal, not a promised result; report coverage and abstention rate beside selective accuracy.
9. Reject patterns whose edge disappears after costs, regime changes or reasonable threshold perturbations.

## Implemented code contract

The reference implementation module `sj_trader.candlestick_patterns` currently detects:
doji, neutral long-lower/upper-shadow small-body geometries, bullish/bearish engulfing, inside/outside bars and bullish/bearish marubozu. It returns morphology metadata only. It does not infer trend context, pivots, support/resistance, volume confirmation, trade probability or order intent. Remaining patterns above are research scope, not implemented features.

## Sources and evidence

- CMT Association, 2025 CMT Program Guide, Level II, Section 4, “Chart Pattern Analysis” and “Candlestick Patterns in the Real World”: context, volume, confirmation and pattern interpretation.
- Moser & Brauneis (2026), “Intraday price forecasts using candlestick patterns in cryptocurrency markets,” International Review of Economics & Finance 108, DOI 10.1016/j.iref.2026.105158. Large cross-market study reports statistically significant predictive information for selected patterns; sample is hourly 2018–2022 and does not establish BTCIRT 10-minute profitability.
- Ho et al. (2022), “Do Candlestick Patterns Work in Cryptocurrency Trading?”, IEEE Big Data 2021, DOI 10.1109/BigData52589.2021.9671826. Finds most of 68 examined patterns had little predictive value in its daily top-23-crypto sample.
- Anghel (2021), “A reality check on trading rule performance in the cryptocurrency market,” Finance Research Letters 39, DOI 10.1016/j.frl.2020.101655. Highlights the need to control data snooping and market frictions.
- Gerritsen et al. (2020), “The profitability of technical trading rules in the Bitcoin market,” Finance Research Letters 34, DOI 10.1016/j.frl.2019.08.011. Finds range-breakout evidence in historical daily BTC sample; not proof for current BTCIRT.
- Deprez & Frömmel (2024), “Are simple technical trading rules profitable in bitcoin markets?”, International Review of Economics & Finance 93, DOI 10.1016/j.iref.2024.05.003. Evaluates many rules with transaction costs and multiple-hypothesis controls.

## Safety boundary

This skill is research guidance only. It cannot grant permissions, override RiskGuard, activate Live mode or place/cancel orders. Unknown, incomplete, stale or conflicting market context must result in abstention.
