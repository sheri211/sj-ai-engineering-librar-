# SJ Trader strategy research suite — Nobitex BTCIRT

## Implemented components

- Buy & Hold benchmark: one spot buy at the first possible next-bar open, sized with all available quote balance after configured fee and adverse slippage; inventory is marked to each candle close and is not sold at the end.
- RSI: Wilder RSI; buy on upward cross through oversold and sell on downward cross through overbought.
- MACD: EMA fast/slow line and signal-line crossovers.
- Bollinger: lower-band reclaim entry and mid-band loss exit.
- Breakout: close crosses above/below the prior lookback high/low; current candle is excluded from the reference range.
- Regime labels: ADX + EMA direction + ATR/close percentage classify unknown, uptrend, downtrend, range, and high-volatility. Descriptive only, not forecasts.
- Walk-forward ranking: chronological prefix-only evaluation; each fold starts with fresh quote cash. Each fold is compared with its own Buy & Hold baseline over the exact same test bars and fee/slippage settings. Ranking uses median excess return, median strategy drawdown and excess-return dispersion.

## Causality and execution assumptions

Signals use only the candle history ending at decision close. The walk-forward engine schedules fills at the next candle open. Buy & Hold uses the same configured fee and adverse slippage assumptions. This is a simplified bar simulator and does not model order-book depth, spread dynamics, partial fills, latency, market impact, tick/step sizes, queue position or outages.

## Evidence gates

The ranking API rejects non-Nobitex/non-BTCIRT manifests, interval mismatches, declared gaps and coverage below the configured threshold. A strategy is eligible only when minimum fold and closed-sell-event evidence thresholds pass, no simulated signals were rejected, and the dataset manifest is explicitly marked complete.

The current Nobitex collector polls recent trades. Its manifests are normally observed_partial_stream; polling can miss activity between requests. Such datasets may be explored, but must not produce an eligible or production-grade strategy ranking. Do not relabel them complete to bypass the gate. There is currently no exchange-certified complete BTCIRT historical dataset in this repository; no claim is made that any strategy beats Buy & Hold on complete actual Nobitex history.

## Ranking score

rank_score = median(strategy return - Buy & Hold return) - median(strategy max drawdown) - (max fold excess return - min fold excess return)/2.

This is a transparent research heuristic, not a statistically calibrated objective or forecast. Every StrategyEvaluation stores the paired per-fold Buy & Hold performance reports and median excess return. Inspect fold dispersion, trade count, fees, rejected signals and drawdowns. Do not tune on the final test period.

All components are research-only. No API credentials, private endpoints, or order submission are used.
