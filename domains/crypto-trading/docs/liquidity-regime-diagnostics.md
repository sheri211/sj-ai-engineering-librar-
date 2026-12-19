# Causal Liquidity Regime Diagnostics

`evaluate_liquidity_regimes` analyzes stored order-book snapshots in local
capture-time order. Each snapshot is checked against its retained raw exchange
payload through the microstructure integrity validator.

## Classifications

- `UNKNOWN`: insufficient causal baseline, stale/invalid observation, large
  midpoint repricing, or a gap that prevents adjacent comparison.
- `NORMAL`: no configured anomaly detected.
- `DEPTH_CONTRACTION`: top-N displayed quote depth contracts by the configured
  fraction between adjacent sufficiently close captures, with midpoint movement
  below the configured bound.
- `SPREAD_WIDENING`: spread exceeds a multiple of the prior rolling median.
- `THIN_BOOK`: displayed quote depth falls below a ratio of the prior rolling
  median, only when midpoint repricing does not make the comparison ambiguous.

The rolling baseline uses only prior valid snapshots, never current or future
observations. Stale/invalid snapshots clear comparison history. A capture gap
prevents adjacent depth-contraction comparison.

## Limits

Depth contraction is not proof of cancellations: it may reflect executions,
re-pricing, feed sampling or other book changes. Midpoint filtering reduces
one confound but does not identify causes. No spoofing, queue position, actual
fills, predictive edge, or profitability is inferred. This is diagnostic and
hypothetical only; it is not connected to Paper or Live execution.
