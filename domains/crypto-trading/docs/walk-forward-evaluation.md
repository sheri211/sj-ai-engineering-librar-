# Walk-forward evaluation

## Implementation

`reference-implementation/sj_trader/walk_forward.py` provides a chronological out-of-sample evaluation harness for deterministic strategies.

For each test-candle close, the strategy receives only the candle prefix available through that close. The decision is timestamped at that candle's exclusive end boundary and the backtest may execute it only at the next candle's open. No future candles are passed into the strategy callback.

The runner creates sequential folds using:
- `training_bars`: minimum historical prefix before the first test decision.
- `test_bars`: maximum number of decision candles in each fold.
- `step_bars`: distance between fold starts; defaults to test window size.

Each fold starts with a fresh quote balance. Fold returns must not be summed or compounded as if they were one continuous portfolio. Overlapping test windows are possible when `step_bars < test_bars`; report them as overlapping samples, not independent observations.

## Data policy

The current runner rejects timestamp misalignment and any candle gap. Split datasets into contiguous segments before evaluation; do not silently bridge gaps. The final candle of each fold is reserved as the next-open execution bar for the last test decision, so it is not itself a decision candle in that fold.

## What this does not do

- It does not fit machine-learning models or optimize strategy parameters.
- It does not select thresholds on training data automatically.
- It does not guarantee independent folds or statistical significance.
- It does not provide a complete buy-and-hold benchmark yet.
- It does not model order-book depth, partial fills, latency or exchange precision.
- It does not access Nobitex or submit orders.

A strategy callback must be deterministic and must calculate its decision only from the supplied history. For credible results, parameter selection must be performed separately inside each training window, then frozen before its test window. The strategy and all assumptions must be versioned.

## Required reporting

For each run, preserve the dataset manifest/fingerprint, symbol and interval, fold boundaries, strategy version, parameters, initial balance, fee/slippage assumptions, fills, rejections, return and drawdown. Do not combine fold outcomes without an explicitly defined portfolio aggregation model.
