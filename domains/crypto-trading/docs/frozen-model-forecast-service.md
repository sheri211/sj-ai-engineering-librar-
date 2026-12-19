# Frozen Model Forecast Service

## Purpose

The frozen-model forecast service separates model training from recurring inference.
A model is trained only when an operator explicitly starts the ML research action.
The resulting model is stored as a content-addressed JSON artifact. A local
scheduler can then evaluate newly available, closed BTCIRT candles without
retraining the model.

This is research and measurement infrastructure only. It has no exchange
credentials, network client, Paper execution adapter, or live order route.

## Artifact lifecycle

1. Train a chronological research model using the local closed-candle dataset.
2. Save the model through `save_active_model_snapshot`.
3. The service writes an immutable artifact named with the market, interval,
   and SHA-256 digest.
4. An active pointer is replaced atomically. It contains only the schema,
   symbol, interval, artifact filename, and digest.
5. Loading validates the pointer identity, restricts the artifact to the
   configured model directory, loads the bounded JSON artifact, and verifies
   its digest.
6. Each artifact digest creates a distinct ledger model version. Retraining
   cannot silently mix observations from a different model snapshot.

The SHA-256 digest detects accidental or unauthorised modification when the
expected digest is trusted. It is not a digital signature or protection against
an attacker who can rewrite both the artifact and active pointer.

## Forecast cycle

`run_forecast_cycle` accepts a validated model directory, a local
`PredictionLedger`, a contiguous sequence of interval-aligned candles, and
the current time.

- Only closed candles are accepted.
- Gaps, duplicates, misaligned timestamps, and a still-open latest candle are
  rejected.
- Mature forecasts are labelled only when the exact target candle exists and
  its close time has passed.
- A forecast is recorded for the latest closed candle.
- The ledger's unique key makes repeated scheduler ticks idempotent.
- Model-version-specific counts prevent mixing timeframes or artifacts.

## Desktop scheduler

The ML tab provides three separate actions:

- **Train and evaluate:** performs chronological research training, writes a
  frozen model snapshot, and runs one forecast cycle.
- **Load saved model:** verifies the selected timeframe's existing artifact
  and active pointer without retraining.
- **Start/stop monitoring:** starts or stops a 30-second local polling timer.

The timer reads only the local SQLite candle store. It does not fetch exchange
data, train a model, or submit orders. A new prediction is possible only after
new closed candles have been added to the local store by a separate data
collection/backfill workflow. The scheduler is not a guarantee of continuous
data availability.

## Operational constraints

- Initial supported market: Nobitex BTCIRT Spot research data.
- No Paper or Live execution integration.
- Probabilities are not assumed calibrated.
- Drift evaluation is not automatically used to retrain or promote a model.
- A missing or invalid artifact, corrupt pointer, insufficient candle history,
  or data gap causes the cycle to fail closed.
- The active model must be loaded or trained again after application restart
  before monitoring can be started.
- Model promotion requires the independent evidence gates documented in
  `ai-to-paper-governance.md` and `paper-promotion` policy. A scheduler run
  does not satisfy those gates.

## Verification

The service tests cover content-addressed snapshots, artifact loading,
idempotent repeated cycles, delayed outcome resolution, rejection of open or
gapped candles, pointer path tampering, and artifact corruption.
