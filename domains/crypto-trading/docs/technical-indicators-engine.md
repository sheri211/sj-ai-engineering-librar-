# Technical Indicators Engine

## Scope

The reference implementation in `reference-implementation/sj_trader/indicators.py` provides deterministic, exchange-independent indicator calculations. It is a calculation library only: it does not fetch data, create signals, size positions, approve risk or submit orders.

## Implemented

- SMA: rolling simple moving average.
- EMA: exponential moving average seeded by the first-period SMA.
- RSI: Wilder-style smoothed gain/loss, with explicit flat-series handling.
- True Range: includes gaps relative to the previous close.
- ATR: Wilder smoothing, seeded by the first-period arithmetic mean of true range.
- ADX: directional movement (+DM/-DM), +DI/-DI and DX with Wilder smoothing; values are bounded to 0..100.
- Bollinger Bands: population standard deviation over the rolling window.
- MACD: fast EMA minus slow EMA, with signal EMA calculated over valid MACD values.

## Calculation contract

- Inputs accept decimal strings, integers or Decimal values; binary floats and booleans are rejected.
- Output is aligned to the input series. Values before the required warm-up window are `None`.
- Periods must be positive integers. MACD requires fast period < slow period.
- OHLCV candles require positive timestamps, positive OHLC prices, non-negative volume and internally consistent high/low bounds.
- No missing candle is silently fabricated or forward-filled by this module.
- All formulas and warm-up conventions must be treated as part of the versioned API. Changing seeding or standard-deviation conventions requires tests and a version note.

## Important conventions and limitations

- EMA initialization affects early values; this implementation uses an SMA seed.
- RSI uses Wilder smoothing. A fully flat window returns 50; no-loss positive movement returns 100; no-gain negative movement returns 0.
- ATR's first output appears at index period-1 and uses the arithmetic mean of the first period true ranges.
- ADX's first output appears at index 2 × period - 2, using the arithmetic mean of the first period DX values; later values use Wilder recursive smoothing. Insufficient history remains `None`.
- Bollinger standard deviation uses population variance (divide by period), not sample variance (period-1).
- MACD signal warm-up starts only after the first valid MACD value.
- Indicators are descriptive transforms, not standalone buy/sell instructions. Thresholds must be tested by market, timeframe and regime.

## Required next tests before strategy use

1. Property tests against independent reference calculations and known published examples.
2. Long-series precision and numerical-stability checks.
3. Candle timestamp ordering, duplicate interval and gap policy in the upstream candle validator.
4. Indicator behavior under missing intervals and exchange outages.
5. No-lookahead integration tests proving a feature at time t uses only candles available by t.
6. Cross-timeframe alignment tests using completed candles only.

## Safety boundary

This module has no exchange credentials, HTTP client, order model or execution function. Forecast and strategy modules may consume its outputs, but the independent risk gateway remains authoritative. Live trading remains disabled by default.
