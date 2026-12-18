# Deterministic Nobitex spot backtest engine

## Current implementation

`reference-implementation/sj_trader/backtest.py` provides a deterministic, long-only spot accounting simulator. It accepts completed OHLCV candles, externally supplied close-time signals and explicit fee/slippage settings. It has no network access, exchange credentials, account access or order execution.

- A signal timestamp represents the close boundary of an input candle.
- The signal is executed at the immediately following candle's open, never at the candle that generated it.
- A missing next interval rejects that signal; it is not silently filled at a later observed candle.
- Buy execution applies adverse upward slippage; sell execution applies adverse downward slippage.
- Fees are charged on executed quote notional.
- Buys require sufficient quote balance; sells require sufficient base quantity. Short positions and borrowing are not supported.
- Equity is marked at each observed candle close. The curve timestamp is the candle's exclusive end boundary.
- The result reports fills, rejections, equity curve, total return and maximum drawdown measured on observed candle closes (not intrabar extremes).

## Important limitations

This is a research baseline, not a production-grade exchange simulator. It currently does not model order-book spread/depth, latency, partial fills, exchange minimum notional, tick/step sizes, queue position, market impact beyond configured slippage, outages, taxes or exact account fee tiers. Those must be added from verified Nobitex rules and validated data before strategy comparisons are trusted.

Signals are supplied to the engine; it does not generate strategies. A strategy adapter must calculate a signal using only data available at the candle close and pass its close-boundary timestamp. The next-bar fill rule is a basic anti-lookahead control, not a substitute for walk-forward/out-of-sample validation.

## Acceptance requirements before strategy use

- Verify fee and precision rules against current official Nobitex market metadata.
- Add independent reference calculations for accounting and drawdown.
- Add property tests for cash/asset conservation and invariants.
- Test deterministic output under shuffled signal input.
- Add walk-forward and out-of-sample evaluation, benchmark comparison and parameter-freeze controls.
- Disclose dataset manifest, gaps, candle source, fee/slippage assumptions and all rejected signals in every report.

The engine does not establish a profitable strategy or a target win rate.
