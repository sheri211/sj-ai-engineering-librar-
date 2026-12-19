# Versioned ML model artifacts

## Purpose

SJ Trader persists research models as bounded, canonical JSON data. Artifacts are
not executable and are never loaded with pickle or joblib. Loading a model does
not connect to Nobitex, place orders, or enable Paper/Live execution.

## Integrity and compatibility

- Schema version: 1.
- Model version and exact feature/class order are checked.
- SHA-256 covers canonical JSON of the complete model payload.
- Duplicate JSON keys, NaN/Infinity, unknown fields, wrong dimensions,
  unsupported versions, and files over 2 MiB are rejected.
- Writes use a temporary file in the destination directory, fsync,
  then atomic os.replace.
- The digest detects accidental or unauthorized modification only when the
  expected digest is trusted separately; an attacker able to replace both
  payload and digest can recompute it. Do not treat this as a digital signature.

## API

- save_model(model, path) returns a SHA-256 hex digest.
- load_model(path) returns (model, SHA-256 hex digest).

Artifacts contain feature scaling, model coefficients, horizon, edge threshold,
training/test counts, model version, and source dataset digest. They do not
contain API keys, account information, or exchange credentials.

## Status

Research persistence only. No automatic retraining, scheduled forecasting,
Paper promotion, or Live execution is introduced by this module.
