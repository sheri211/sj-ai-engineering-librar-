# Causal Market-State Fusion

`evaluate_market_state` combines the causal liquidity-regime report with a
rolling persistence measure for displayed quote-depth imbalance.

## What it measures

- Bid/ask displayed quote-depth dominance across the first N visible levels.
- The fraction of directional observations in the rolling window that agree
  with the current displayed-depth direction.
- Liquidity stress inherited from spread widening, thin displayed depth, or
  observed depth contraction.
- Episodes of repeated depth-contraction observations.

The rolling window is causal: only the current and earlier valid captures are
used. Stale/invalid observations and capture gaps reset the persistence window.
A minimum directional sample count is required before persistence is reported.

## Composite states

- `LIQUIDITY_STRESS`
- `PERSISTENT_BID_DEPTH_DOMINANCE`
- `PERSISTENT_ASK_DEPTH_DOMINANCE`
- `BALANCED_DISPLAYED_DEPTH`
- `MIXED_DISPLAYED_DEPTH`
- `INSUFFICIENT_DIRECTIONAL_HISTORY`
- `UNKNOWN`

"Bid/ask depth dominance" describes resting visible quote depth only. It is not
signed aggressive trade flow, buying/selling intent, or a prediction of price.

## Safety and limitations

Depth contraction episodes are recorded using an explicit configurable
fractional drop threshold (default 40%), independently of the single primary
regime label; therefore a simultaneous thin-book/spread classification does
not erase the contraction observation. They describe repeated observed
reductions in visible depth and do not prove order cancellations or spoofing. Snapshot sampling
can miss events between captures. No execution, Paper or Live order routing is
performed. The report is hypothetical research output and makes no claim of
predictive edge or profitability.


## Windows PowerShell

From the `reference-implementation` directory, after collecting public BTCIRT
order-book snapshots:

```powershell
python .\scripts\report_market_state.py --database .\data\nobitex-market.sqlite3 --symbol BTCIRT --start-ms <START_UNIX_MS> --end-ms <END_UNIX_MS> --top-n 5 --imbalance-window 5 --minimum-directional-samples 4 --persistence-threshold 0.80
```

Replace the timestamp placeholders with real Unix-millisecond values. The end
timestamp is exclusive. A short or sparse dataset will produce UNKNOWN or
insufficient-history states rather than fabricated directional evidence.
