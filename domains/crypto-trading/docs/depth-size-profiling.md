# Historical visible-depth size profiling

`sj_trader.depth_profile.evaluate_depth_size_profile` sweeps caller-supplied
base-asset quantities against every locally captured order-book snapshot in a
selected local-capture time interval. It runs both buy-side ask sweeps and
sell-side bid sweeps.

For each side and quantity it reports:
- number of captured snapshots;
- fully visible, partially visible, stale and invalid observations;
- full-size visible-depth coverage;
- median and nearest-rank p95 midpoint-relative implementation shortfall,
  calculated only when the full requested size is displayed;
- median quote notional of fully visible sweeps.

A partial sweep is not promoted to a full-size cost observation. No missing
quantity is priced at an invented level. Empty windows report zero coverage and
no cost percentiles. All values are hypothetical snapshots, not realized fills.

## Interpretation boundaries

The analysis uses public snapshots captured locally during the collection
window. It cannot reconstruct earlier order-book history. It does not model
queue priority, hidden liquidity, cancellations, book changes after capture,
exchange acceptance, matching-engine processing, or actual fill probability.
Fees are excluded. Do not add these diagnostics to backtest PnL as if they were
realized transaction costs. A future strategy-level integration must choose a
single cost decomposition to avoid double-counting spread and slippage.

## Windows workflow

From the `reference-implementation` directory, collect forward-only public
BTCIRT order-book observations. The minimum request interval is five seconds;
ten seconds is the default:

```powershell
python .\scripts\capture_nobitex_orderbook.py --database .\data\nobitex-market.sqlite3 --symbol BTCIRT --duration-seconds 3600 --interval-seconds 10
```

Then report visible-depth coverage for BTC sizes such as 0.001, 0.005 and 0.01.
Replace the timestamp placeholders with the actual local-capture Unix-millisecond
window:

```powershell
python .\scripts\report_depth_profile.py --database .\data\nobitex-market.sqlite3 --symbol BTCIRT --start-ms <START_UNIX_MS> --end-ms <END_UNIX_MS> --quantities 0.001,0.005,0.01 --maximum-exchange-age-ms 2000
```

The SQLite database remains local. The report is descriptive research evidence;
do not interpret its visible-depth coverage as the probability of a live fill.
