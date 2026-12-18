# Nobitex market regime detection

## Implemented scope

The reference implementation includes a deterministic, explainable classifier for a supplied sequence of BTCIRT candles. It currently labels the latest supplied candle as one of:

- `unknown`: insufficient ADX/ATR warm-up history.
- `high_volatility`: ATR as a percentage of close meets an explicitly supplied threshold.
- `trending`: ADX meets the configured trend-strength threshold.
- `ranging`: ADX is at or below the configured range-strength threshold.
- `transitional`: ADX lies between the range and trend thresholds.

ADX is a measure of trend strength, not direction. The classifier does not claim bullish/bearish direction, forecast future price, identify news shocks, or infer liquidity. News and liquidity require separate verified sources such as timestamped news provenance and order-book/spread measurements; they must not be inferred from candles alone.

## Threshold policy

Default ADX thresholds (25 for trend strength and 20 for range strength) are conventional heuristics, not fitted Nobitex parameters and not evidence of profitability. Both are configurable and validated. High-volatility classification is disabled unless the caller explicitly supplies an ATR-percent threshold because volatility levels depend on timeframe and instrument.

Before strategy use, thresholds must be calibrated only on training data, frozen before out-of-sample evaluation, and tested across multiple market periods. Do not optimize and report performance on the same interval.

## Safety and data requirements

- The caller must pass completed, validated candles in strictly increasing timestamp order.
- Insufficient history returns `unknown`; the classifier does not fill missing candles.
- The module is deterministic and has no network, API-key, account, or order access.
- Regime labels are descriptive context only and do not authorize a trade.
- Risk controls and execution gates remain independent and authoritative.
