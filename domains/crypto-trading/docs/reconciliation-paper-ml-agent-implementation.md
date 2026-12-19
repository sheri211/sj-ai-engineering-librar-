# SJ Trader — Reconciliation, Paper Matching and Agent/ML Pipeline

Updated: 2026-12-19

This document records the current implementation boundary. It is not a claim of live-account verification or production readiness.

## 1. Nobitex order and trade pagination

Implementation: `reference-implementation/sj_trader/nobitex_private.py`

- `order_history(status="all")` requests all documented order states, with bounded page/pageSize pagination.
- `open_orders()` remains a convenience filter over the open-state query.
- `trade_history()` paginates with a stable `fromId` cursor and checks that the cursor advances.
- Stable IDs are required; identical duplicates are deduplicated and conflicting duplicates fail closed.
- The caller can bound page size and page count. Exceeding the bound is an error, not a silently incomplete success.
- The private API adapter remains read-only. No create/cancel/withdraw/transfer endpoint was added.
- Nobitex user-trade history is a rolling recent-history endpoint (three-day window per the documented contract); it is not a substitute for an indefinitely complete archival ledger.

## 2. Open and terminal order states

The account snapshot now carries:
- `orders`: all retrieved BTCIRT Spot orders with status=all.
- `open_orders`: only Active and PartiallyDone orders.
- `recent_trades`: independently retrieved user fills.

The order journal keeps terminal states and rejects invalid state transitions, decreasing cumulative fills, identity changes and older observations. An order disappearing from the open list is not interpreted as proof that it never existed.

## 3. Independent balance, order, fill and fee reconciliation

Implementation:
- `sj_trader/reconciliation.py`
- `sj_trader/account_sync.py`
- `sj_trader/reconciliation_store.py`

The strict account adapter normalizes BTC/IRT wallets, all-status orders and user trades. Missing IDs, missing fee fields, invalid decimal values, unexpected timestamps and unsupported currency pairs fail closed; missing fees are never silently treated as zero.

The reconciliation engine compares:
- available and locked BTC/IRT balances;
- order identity, side, status, original amount, cumulative matched amount and order fee;
- independent trade IDs, parent order IDs, side, quantity, price, fee and timestamp.

Every mismatch is represented as a categorized difference. Missing remote/local records are critical. Trade fees are checked independently from order-level cumulative fields. The local input records must come from the durable local journal; callers must not manufacture local snapshots from the remote response being checked.

## 4. Durable mismatch latch and emergency stop

Implementation:
- `RiskGuard(database=...)` persists halt state in SQLite.
- `ReconciliationStore(database=...)` stores timestamped reconciliation reports and a durable mismatch latch.

Use the same protected local SQLite file for both stores when the reconciliation mismatch must trip the execution risk guard. A mismatch calls `risk_guard.emergency_stop("reconciliation_mismatch")`. Restarting the process does not clear the risk latch. Reset requires:
1. explicit operator confirmation;
2. passed health checks;
3. a latest consistent reconciliation report;
4. explicit reset of the reconciliation latch and RiskGuard latch.

A consistent report does not automatically clear an existing halt. This is intentional fail-closed behavior.

## 5. Latency and partial-fill Paper matching

Implementation: `sj_trader/paper_matching.py`

The simulator adds:
- configurable submission-to-eligibility latency;
- limit-price protection;
- participation-rate caps on each visible book level;
- partial fills across successive order-book snapshots;
- persistent order state and idempotent client IDs;
- routing only through `PaperExecutionController`, so RiskGuard and the local Paper ledger still apply.

Default settings are 250 ms latency and 20% participation per displayed level. These are conservative simulation parameters, not measured Nobitex latency or a claim to reproduce the exchange matching engine. The model does not yet reproduce hidden liquidity, exact queue priority, maker queue position, cancel/replace races or exchange-specific matching internals. It is a marketable-limit visible-liquidity model, not a full Level-3 order queue simulator.

## 6. Real BTCIRT data and out-of-sample ML

Implementation:
- `scripts/run_real_btcirt_validation.py`
- `sj_trader/historical_data.py`
- `sj_trader/ml_walk_forward.py`

The one-command script fetches public Nobitex BTCIRT OHLC, stores raw pages and a dataset manifest, then evaluates chronological expanding-window outer folds. Each fold fits only on its past prefix and scores a later non-overlapping block. It reports dataset hash, coverage, fold metrics, accuracy, balanced accuracy, always-flat baseline accuracy, Brier score and log loss.

Windows PowerShell example, from the `reference-implementation` directory:

```powershell
$to = [DateTimeOffset]::UtcNow.ToUnixTimeSeconds()
$from = [DateTimeOffset]::UtcNow.AddDays(-365).ToUnixTimeSeconds()
python .\scripts\run_real_btcirt_validation.py --from $from --to $to --resolution 5 --folds 5 --output .\reports\real-btcirt-validation.json
```

The run requires network access to the official public Nobitex OHLC endpoint. No real dataset metrics are claimed until the command is actually executed and its JSON report inspected. The current pipeline deliberately sets `promotion_eligible=false` because public OHLC completeness is not independently exchange-certified. An ML model must not be promoted merely because a script ran or a score looks high.

## 7. Specialist agents connected to Paper

Implementation: `sj_trader/agent_paper.py`

- The bridge accepts Order Flow, validated News and ML forecast reports.
- Existing typed adapters convert those reports into timestamped `AgentEvidence`.
- The Meta-Agent enforces freshness, reliability, evidence-count, minimum-agent, confidence and agreement gates.
- ABSTAIN means no Paper order.
- Analysis is side-effect-free by default (`execute=False`).
- If execution is explicitly requested, the only execution boundary is `PaperExecutionController`; RiskGuard remains mandatory.
- The bridge has no exchange client, API key, or live-order path.

The news agent still needs a configured, licensed and independently validated news feed. A keyword-based or manually supplied news report is not equivalent to a production real-time news service. Agent weights and reliability must be calibrated on out-of-sample evidence; defaults are not validated trading weights.

## Safety and verification status

- Spot BTCIRT only.
- Private API remains read-only.
- No live order route, margin, leverage, futures, shorting, withdrawal or transfer.
- Paper matching is local-only.
- No 70% accuracy or profitability guarantee.
- CI tests are mocked/unit tests. They do not prove official API-key signature compatibility or live-account correctness.
- The public BTCIRT ML pipeline has been added but has not yet produced a verified real-data result in this commit history.
