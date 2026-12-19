# Persisted regime-aware drift monitoring

## Data flow

`drift_service.evaluate_persisted_regime_drift` reads only already-labelled forecasts from the durable PredictionLedger. It groups those observations by a caller-supplied map of exact forecast timestamp to causal `RegimePoint`, then evaluates each regime with an independent frozen baseline and later current window.

The caller must create regime labels using only candles available at the corresponding prediction timestamp. Timestamp matching is exact: missing labels are excluded, never interpolated or inferred. The function supports a symbol filter (BTCIRT by default) so other markets cannot contaminate the BTCIRT monitoring window.

## Per-regime states

- `warming_up`: not enough matured labelled observations for the full baseline/current windows.
- `no_drift_detected`: both windows are complete and configured drift thresholds did not trigger.
- `drift_detected`: accuracy drop, probability quality degradation, or feature-distribution shift crossed a configured threshold.

A regime with no exact timestamp matches is omitted; it is not reported as healthy. Each regime has independent windows and thresholds inherited from ModelDriftMonitor. Sample sizes should be reviewed before interpreting an alert.

## Safety and limitations

This is diagnostic-only. It does not retrain models, change agent weights, approve Paper promotion, or submit orders. It does not fetch market candles or classify regimes itself: the caller must provide verified causal regime annotations. The current ledger stores forecasts and features, not candle manifests sufficient to reconstruct regime labels by itself. Persist the regime configuration and source-data manifest alongside research reports for reproducibility.

Drift alerts are not proof that a strategy is unprofitable, and absence of an alert is not proof of safety. No Live route is enabled.
