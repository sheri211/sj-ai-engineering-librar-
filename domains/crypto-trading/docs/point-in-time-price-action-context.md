# Point-in-Time Multi-Timeframe Price Action Context

## Timestamp contract

- Candle.timestamp_ms is the candle interval start in Unix milliseconds, as persisted by the historical OHLC adapter and local candle store.
- Both analysis engines require explicit interval_ms.
- A bar becomes available at its exclusive close boundary: timestamp_ms + interval_ms.
- A swing pivot becomes available only at the close of the right-side confirmation bar.
- Gaps are rejected rather than treating non-adjacent bars as consecutive.
- Incomplete higher-timeframe candles are excluded at each as-of timestamp.

## Multi-timeframe behavior

TimeframeInput declares the timeframe name, interval and candles. The engine returns completed-bar count, structure report, pattern matches and latest available timestamp. Structural alignment is bullish, bearish, conflicting or unknown. Unknown and conflicting are descriptive states, not instructions to trade.

## Walk-forward behavior

build_walk_forward_price_action_contexts emits one report per strictly increasing decision timestamp. Each report uses only bars whose close boundary is no later than that decision time. Future candles may be present in input but are excluded from earlier reports.

## Boundaries

- Candlestick patterns and market structure derive from the same OHLCV source. They are correlated features, not independent votes.
- The module does not estimate profitability, pattern probabilities, order-book liquidity, actual fills or trade authorization.
- It does not modify PnL or connect to private APIs.
- Output is research-only and cannot bypass RiskGuard or enable Live trading.

## Validation

Tests cover interval-start semantics, close-time availability, incomplete higher-timeframe exclusion, future-bar isolation and gapped-data rejection.
