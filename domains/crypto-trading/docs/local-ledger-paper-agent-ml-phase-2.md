# SJ Trader — local ledger, Paper Matching, Agent Bridge and real BTCIRT ML

Updated: 2026-12-19

## 1. Independent account ledger and reconciliation

`LocalAccountLedger` is a separate SQLite ledger. It does not import, copy or mirror the current Nobitex account snapshot. Its independent evidence consists of:

- An operator-confirmed opening balance for BTC and RLS, split into available and locked buckets.
- Signed local asset movements. Each movement requires a transaction ID, asset, bucket, exact Decimal delta, movement type, source reference and timestamp.
- Locally sourced order records and trade/fill records, each with stable IDs and provenance.
- Explicit fee movements in the actual fee currency. A fee is never assumed to be BTC or RLS from the trade's numeric fee field.

The Workbench security tab provides:
1. One-time immutable opening-balance setup.
2. Atomic JSON bundle import using schema version 1.
3. Read-only Nobitex snapshot and reconciliation.
4. Operator-confirmed reconciliation-latch reset, only after the latest report is consistent.

Schema: `local-account-ledger-bundle.schema.json`.

A bundle must be produced from a genuinely independent local source (for example, a locally saved exchange trade export or an accounting journal). Never use the current remote snapshot as both local and remote input. If the local order or trade journal is empty, that dimension is skipped rather than falsely compared to an empty list; Workbench explicitly marks it unverified. In particular, `checked_orders=0` or `checked_trades=0` is not a pass.

Reconciliation covers only the exchange's available private history. Nobitex trade-history API is limited to the recent three-day window, so the local ledger must be maintained continuously or supplemented by independently imported older fills.

### Local bundle format

Top-level keys are exact: `schema_version`, `source`, `exported_at_ms`, `opening_balances`, `movements`, `orders`, `trades`.

- `opening_balances`: `currency` (`btc` or `rls`), `available`, `locked`.
- `movements`: `transaction_id`, `currency`, `bucket`, signed `delta`, `kind`, `source_ref`, `created_at_ms`.
- `orders`: independent order ID/client ID, symbol, side, status, amount, cumulative filled amount and fee.
- `trades`: independent trade ID/order ID, symbol, side, quantity, price, fee and timestamp.

All monetary values are decimal strings, never JSON floating-point numbers. Import is one SQLite transaction: any invalid row or negative resulting balance rolls the entire bundle back.

## 2. Paper Matching in Workbench

The Paper tab now exposes the persistent limit matching simulator:

- 350 ms configured simulated latency.
- Maximum 20% participation of visible order-book liquidity per processed snapshot.
- Limit-price enforcement.
- Partial fills and persistent order states.
- SQLite idempotency by client ID.
- A book snapshot timestamp can be consumed only once per simulated order.
- Every fill still passes through `PaperExecutionController` and `RiskGuard`.

This is a visible-liquidity approximation, not Level-3 queue priority, hidden-liquidity or exchange matching-engine emulation. The 500-order restart soak test exercises persistence and idempotency, but does not prove months of unattended operation or production reliability.

## 3. Specialist Agent Bridge

The Workbench can now request:
- Current public BTCIRT order book and recent public trades for Order Flow analysis.
- The saved, versioned ML model for a causal forecast.
- A timestamp/provenance-aware news input contract.

The News provider is deliberately **not configured**. The bridge supplies an explicit insufficient-news report, so the three-agent Meta-Agent gate must return `ABSTAIN` rather than manufacture a news signal. This is intentional fail-closed behavior, not a missing success state. No Paper order is created by analysis. If a valid council decision is eventually available, a human must approve sending it to the Paper Limit Matching queue; the resulting order may remain unfilled.

The current public trade API's `type` field is not independently proven to represent maker/aggressor side. Therefore Order Flow output is advisory and must not be interpreted as authoritative aggressor classification.

## 4. Real BTCIRT ML validation

Workflow: `.github/workflows/real-btcirt-validation.yml`.

It fetches one year of public BTCIRT hourly OHLC data, persists raw pages and candles, builds a dataset manifest, and runs five expanding-window, purged out-of-sample folds. The JSON report includes:
- requested range and data coverage;
- page count and observed closed-candle count;
- dataset SHA-256;
- fold train/test ranges and sample counts;
- Accuracy, Balanced Accuracy, always-flat baseline, Brier score and Log Loss;
- explicit research blockers and promotion blockers.

The API's hourly candle boundaries can follow the exchange's local timezone (UTC+03:30), so Unix-epoch modulo alignment is not a valid invariant. The implementation now infers the candle phase from observed data and still requires exact contiguous cadence.

A completed network fetch is not equivalent to a completed ML validation. A report is accepted only when the workflow produces the JSON artifact and the metrics have been reviewed. The workflow never promotes a model or enables live trading. Exchange history completeness remains independently uncertified, so `promotion_eligible` stays false.

### Measured 2026-12-19 result

The reproducible run completed successfully (workflow run 50451004251):
- 8,760 hourly candles received; 8,759 closed slots; observed coverage 100% across the aligned requested slots.
- 2,500 sequential OOS predictions across five 500-sample folds.
- Accuracy 45.24%; Balanced Accuracy 36.21%.
- Always-flat accuracy baseline 16.12%; stronger majority-class baseline 43.48%.
- Only 2 of 5 folds beat their own majority-class baseline. The fold-robustness gate therefore sets `research_eligible=false`.
- Brier score 0.6218; Log Loss 1.0219.
- Dataset SHA-256: `ccaeac56f23047c5667efd1f85b6e6d83548bb190851d0849fdb7fee7f8477d2`.

This model does not meet the previously discussed 70% accuracy ambition. Its aggregate accuracy is only 1.76 percentage points above the majority-class baseline, and it loses to that baseline in three of five folds. These are three-class directional labels over a three-candle horizon, not realized trading returns. No fee/slippage-aware strategy PnL, drawdown or capital growth has been established. Do not use this model as a trading signal or promote it.


## 5. Safety invariants

- No live order placement, cancellation, withdrawal or transfer route was added.
- No margin, leverage, futures, shorting or borrowing.
- API credentials remain in Windows Credential Manager.
- Read-only private API access only.
- Any mismatch or reconciliation failure trips the durable RiskGuard stop.
- The reconciliation latch is not cleared automatically. Reset requires a fresh (under five minutes) consistent report with independently checked balances, orders and trades, a nonempty local ledger, runtime checks, and an explicit human attestation that the local order history and the rolling three-day trade history cover the full comparison window. The UI cannot independently prove that source completeness claim.
- The reconciliation reset action cannot clear unrelated manual kill-switch or daily-loss stops.
- A matching numeric `fee` field is not proof of fee-currency equivalence. Nobitex's currently normalized response does not provide a verified fee-currency field in this implementation. Asset-level journal movements can affect balance reconciliation, but per-fill fee denomination is explicitly not certified.
- Paper matching and agent analysis cannot bypass the RiskGuard.

## 6. Verification still required

The automated test suite covers deterministic unit behavior, SQLite restart behavior, import rollback, repeated-book protection, and a 500-order restart soak. It does not replace:
- a real private Nobitex account verification with read-only credentials;
- a real independent local export import from the user's account;
- full Windows desktop interaction testing on the target machine;
- real ML report review after the Actions workflow finishes;
- licensed, independently validated news provider integration;
- longer multi-day soak and crash-injection testing.

No accuracy, win-rate or profitability target is assumed or guaranteed.
