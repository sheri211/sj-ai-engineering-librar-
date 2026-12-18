# EMA crossover research strategy

The reference implementation includes `EmaCrossoverStrategy`, a deterministic example strategy for testing the strategy-to-backtest pipeline.

## Signal contract

- Uses Decimal close prices and the existing EMA implementation.
- Requires at least `slow_period + 1` candles.
- Emits BUY only when the fast EMA crosses from at-or-below to above the slow EMA.
- Emits SELL only when the fast EMA crosses from at-or-above to below the slow EMA.
- Emits no signal between crossovers.
- The signal is timestamped by the walk-forward runner at the current candle's close boundary and can execute no earlier than the next candle open.

The default 12/26 periods and 0.001 base-asset quantity are illustrative software defaults, not calibrated Nobitex settings or investment recommendations. The strategy is stateless: it reports crossovers, not desired portfolio allocation. A fold that begins after an earlier bullish crossover starts flat and will not assume a position merely because the fast EMA is already above the slow EMA.

## Known limitations

This example does not include regime filters, position sizing, stop-loss, take-profit, order-book data, transaction minimums, precision constraints, exchange fee tiers or portfolio-level risk controls. It is not evidence of profitability and should not be used in live trading.

Use it only as a deterministic test strategy for the backtest and walk-forward pipeline. Any parameter selection must be done within training windows and frozen before evaluating each out-of-sample window.
