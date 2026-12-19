# SJ Trader — Trading and Bot Engineering Research

Date: 2026-12-20  
Scope: Nobitex BTCIRT spot, Windows-first, local-first, research and paper execution.  
Decision: retain the existing SJ Trader architecture and strengthen its evidence, execution, and operational controls. Do not import a large third-party engine wholesale.

## Executive findings

1. A trading bot is not a signal generator. It is a controlled event-driven system comprising market-data ingestion, normalized time-series storage, strategy evaluation, portfolio/risk controls, order lifecycle, execution simulation, reconciliation, observability, and recovery.
2. Research, backtest, paper, and live modes must share explicit data contracts but remain separately permissioned. Live order routing stays disabled until private API behavior, order-state recovery, balances, fees, and reconciliation are verified.
3. Backtests must use only information available at decision time, closed candles, realistic fees/spread/slippage/latency/partial fills/rejections, and chronological out-of-sample evaluation. A profitable gross curve is not evidence of net edge.
4. Exchange trade rows in the current Nobitex public response do not expose a stable trade identifier in the documented sample. Exact raw-payload replay can be idempotent; overlapping but non-identical windows cannot safely be deduplicated by guessing a key.
5. The current public trade endpoint is a recent-trade feed, not a complete historical tape. Historical research must use the documented OHLC endpoint and locally captured order-book observations; each has separate completeness limits.
6. Multiple agents reading the same BTCIRT OHLCV source are correlated features, not independent confirmations. Provenance and independence must be explicit; absent independent provenance, the council should abstain.
7. No third-party repository reviewed is accepted as a proven profitable Nobitex strategy. Reuse engineering patterns only, subject to license and API compatibility review.

## Engineering patterns reviewed

### Freqtrade
Useful patterns:
- separate backtesting and dry-run/forward testing;
- explicit fee-aware backtests;
- lookahead analysis and recursive-indicator analysis;
- warnings that simulated fills and next-candle assumptions differ from live execution.

SJ Trader adaptation:
- keep the existing research/paper separation;
- add/maintain explicit lookahead tests for every strategy feature;
- compare backtest fills with paper observations rather than assuming all orders fill.

References:
- https://www.freqtrade.io/en/stable/strategy-101/
- https://www.freqtrade.io/en/stable/backtesting/
- https://www.freqtrade.io/en/stable/lookahead-analysis/

### Hummingbot
Useful patterns:
- modular strategy components;
- market data providers separated from order executors;
- controllers coordinating bounded executors;
- paper-trading mode that does not require real exchange credentials for supported strategies.

SJ Trader adaptation:
- keep execution intent separate from execution adapter;
- use governed, bounded paper executors;
- never let an agent call arbitrary exchange endpoints.

References:
- https://hummingbot.org/strategies/
- https://hummingbot.org/client/global-configs/paper-trade/

### NautilusTrader
Useful patterns:
- event-driven architecture;
- consistent domain model across research, deterministic simulation, and live environments;
- explicit handling of the differences between simulated and live venue/transport/recovery behavior;
- order and portfolio state as first-class system components.

SJ Trader adaptation:
- strengthen event timestamps, durable order state, recovery, and reconciliation;
- do not replace the current implementation with the Rust engine until a migration case is proven.

References:
- https://nautilustrader.io/docs/latest/concepts/overview/
- https://nautilustrader.io/docs/latest/concepts/backtesting/
- https://nautilustrader.io/docs/latest/concepts/live/

## Nobitex data contracts to preserve

The official Nobitex API documentation currently describes:
- public order book: `GET /v3/orderbook/SYMBOL`, no token, with a stated 300 requests/minute limit;
- public recent trades: `GET /v2/trades/SYMBOL`, no token, with a stated 60 requests/minute limit;
- market OHLC history: `GET /market/udf/history`, with timestamps in Unix seconds in the documented response;
- public order-book responses include exchange update time and bid/ask levels.

Operational interpretation:
- use the currently documented `apiv2.nobitex.ir` host;
- keep a conservative local rate guard and exponential backoff for transient failures;
- record exchange event time, local request start, local receive time, raw response hash, and parser/schema version;
- reject stale, future-dated, malformed, or incomplete observations from strategy decisions;
- never infer aggressor-side semantics from a field unless the exchange documents that exact meaning;
- do not treat the recent-trades endpoint as a complete trade history.

Reference:
- https://github.com/nobitex/docs-api/blob/master/source/includes/_market_data.md
- https://apidocs.nobitex.ir/

## Strategy and market-analysis standards

The application should treat the following as separate feature families, not as guaranteed profitable strategies:

- trend: moving-average slope, market structure HH/HL and LH/LL, close-confirmed BOS/CHoCH;
- momentum: RSI/MACD/returns, with parameters selected only inside training folds;
- volatility: ATR/realized volatility and volatility regime;
- mean reversion: distance from robust rolling reference, only when spread/depth conditions permit;
- candle geometry: engulfing, doji, range expansion, wick/body ratios; context required;
- market microstructure: spread, depth, imbalance, microprice, depth contraction, snapshot age;
- execution: available depth, participation cap, latency, partial fills, rejection and cancellation risk;
- portfolio/risk: max notional, max exposure, daily loss, drawdown, cooldown, kill switch.

Any feature derived from the same BTCIRT OHLCV stream shares the same source group. It cannot be counted as independent confirmation by an AI council.

## Validation protocol

1. Validate source schema, time zone, candle start/close semantics, duplicates, gaps, and raw-data hashes.
2. Freeze a point-in-time dataset manifest before model or strategy evaluation.
3. Use chronological expanding or rolling walk-forward folds; purge/embargo overlapping labels where the horizon requires it.
4. Fit normalization, feature selection, hyperparameters, and thresholds only within training/inner-validation partitions.
5. Keep a final untouched holdout; do not repeatedly tune against it.
6. Compare against Always Flat, Buy & Hold, and a simple momentum baseline on identical timestamps and initial equity.
7. Include fee, spread, slippage, latency, depth, partial-fill, and rejection scenarios; report assumptions separately from exchange-verified values.
8. Report net return, max drawdown, turnover, exposure, fills/rejections, fee totals, Sharpe/Sortino with sample-size caveats, and regime-level results.
9. Use bootstrap confidence intervals and multiple-comparison controls before declaring an edge.
10. Run forward Paper for a meaningful period and reconcile the local ledger against independent exchange snapshots before any live consideration.

## Current implementation issue found during Windows UI review

The Workbench appended every parsed recent-trade response to its chart even when SQLite had already identified the raw response as an exact replay. This caused repeated chart segments on identical responses. The raw public trade schema has no stable trade ID in the documented response, so the safe correction is to append only when the raw batch is newly inserted; do not invent cross-response deduplication keys.

A regression test now covers exact payload replay and the 500-point chart bound. This is a narrow correction, not proof that all chart data is a complete market tape.

## Licensing and reuse decision

- Freqtrade is GPL-3.0; Hummingbot is Apache-2.0; NautilusTrader has its own published license terms. Their architecture and documentation may inform design, but copying code requires file-level license and dependency review.
- Nobitex's official API documentation repository is Apache-2.0; API documentation is the primary contract reference.
- Avoid importing repositories with missing/unclear licensing, unresolved merge conflicts, hard-coded exchange aliases, unverified live claims, or unsafe arbitrary endpoint surfaces.

## Current safety boundary

- Spot BTCIRT only.
- Research and paper execution only.
- No margin, leverage, shorting, borrowing, withdrawal, transfer, or arbitrary request escape hatch.
- Live order placement remains disabled.
- API secrets must remain in Windows Credential Manager/DPAPI and must never be pasted into chat or committed.
- No strategy is approved by a target accuracy percentage or an attractive backtest alone.
