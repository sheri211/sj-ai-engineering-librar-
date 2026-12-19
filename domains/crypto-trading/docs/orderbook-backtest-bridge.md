# Order-book diagnostics for walk-forward backtests

## Purpose

The BTCIRT research runner can now attach locally captured order-book depth
observations to accepted fills and rejected execution attempts from each
out-of-sample walk-forward fold.
This retains the strategy's signal decision timestamp and requested base
quantity, but selects the latest snapshot locally captured no later than the
simulated next-bar execution timestamp. The replay still checks exchange
timestamp and both freshness limits.

## What the report means

For each strategy and fold, the report records:
- accepted OHLC-backtest fills submitted to the replay;
- rejected execution attempts replayed separately, without treating them as fills;
- all rejected signal counts, including scheduling rejections that have no valid
  execution timestamp and therefore cannot be replayed;
- full-depth estimates, partial-depth estimates, missing snapshots, stale
  snapshots, and invalid snapshots;
- full-fill coverage, calculated against accepted fills only;
- median and nearest-rank p95 implementation shortfall for fully-filled
  depth estimates only.

Partial fills are excluded from aggregate shortfall statistics because their
VWAPs represent different fractions of requested order size. Their count and
unfilled quantity remain visible in the underlying replay observations.

Run the research script as usual. The order-book diagnostic age limits can be
adjusted with `--orderbook-max-capture-age-ms` and
`--orderbook-max-exchange-age-ms` (both default to 2000 milliseconds). The
runner reads the existing SQLite order-book snapshots; it does not fetch data
or place orders.

## Important interpretation limits

1. **Not actual execution.** A visible-depth sweep is a hypothetical estimate.
   It does not model hidden liquidity, queue priority, cancellations, matching
   engine latency, or the user's actual order acceptance.
2. **Next-open snapshot, not actual matching-engine execution.** The OHLC
   backtest executes at the next candle open. The bridge selects a snapshot
   available by that simulated execution timestamp, so it can reflect book
   changes after the signal decision without look-ahead. It still does not
   model network/processing latency, book changes during order transit, queue
   position, or actual matching-engine fills. The next-open timestamp is a
   simulation reference, not proof the user's order could have reached the
   exchange at that exact instant.
3. **Rejected signals are separate.** `BacktestResult` retains each rejected
   signal's side, requested quantity, reason, stage, and (for execution-stage
   rejections) simulated execution timestamp. These execution attempts receive
   a separate order-book replay and separate full/partial/missing/stale/invalid
   counts; they are never merged into accepted-fill coverage or PnL. Scheduling
   rejections such as `no_next_candle` and `next_candle_gap` have no valid
   execution timestamp, so they are counted but not replayed. A hypothetical
   depth estimate for a rejected attempt does not mean the order would have
   been accepted by the exchange or that the rejection reason is resolved.
4. **No double counting.** Order-book shortfall is not added to backtest PnL.
   Existing fee, spread, and slippage assumptions remain separate scenario
   inputs. Do not add the reported shortfall to those costs without designing
   an explicit decomposition that prevents spread/impact from being charged
   twice.
5. **No snapshots means no evidence.** Missing/stale/invalid snapshots remain
   uncovered; they are never converted to zero cost or silently replaced by
   an older book.
6. **No live route.** The bridge reads local research data only. It cannot
   enable Live mode or submit an exchange order.

The JSON output includes `orderbook_diagnostics.hypothetical_only=true` and
`actual_fills_verified=false`. A strategy's reported net return and
eligibility are unchanged by this diagnostic.
