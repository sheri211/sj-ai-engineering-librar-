---
name: ml-model-governance
description: Govern machine-learning signals with leakage controls, calibration, drift monitoring, explainability and human approval.
version: 1.0.0
status: draft
---
# ML Model Governance

## Purpose
Constrain ML components to research or advisory roles until their incremental value, calibration and operational safety are demonstrated.

## Workflow
1. Define prediction target, horizon, label construction and decision-time availability.
2. Split chronologically and fit all preprocessing only on training data.
3. Keep feature lineage, model code, data hash, parameters and random seeds.
4. Evaluate calibration, precision/recall, expected utility after costs and uncertainty, not accuracy alone.
5. Compare against simple non-ML baselines and no-trade.
6. Monitor feature drift, prediction drift, calibration decay and missing-input rates.
7. Define abstention thresholds and fallback to NO_TRADE.
8. Version models and require independent review before any deployment change.
9. Prevent models and LLM agents from accessing secrets or directly invoking order transport.

## Validation
- Tests detect leakage, shuffled splits, missing features and model-version mismatch.
- Drift tests trigger safe abstention.
- Prediction uncertainty is exposed to downstream risk gates.
- Model failure cannot enable or bypass live trading.
