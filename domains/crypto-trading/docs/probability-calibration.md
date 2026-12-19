# Probability Calibration for SJ Trader

## Purpose

The ML baseline emits three class probabilities (Down, Flat, Up). Softmax
outputs are normalized scores; normalization alone does not make them calibrated
probabilities. The calibration module measures and, where justified, adjusts
confidence using scalar temperature scaling.

## Method

`sj_trader.probability_calibration.fit_temperature`:

- accepts only three-class probability rows and integer labels 0/1/2;
- rejects non-finite, out-of-range, non-normalized, mismatched, or undersized data;
- fits one scalar temperature in the bounded interval [0.25, 4.0];
- minimizes multiclass log-loss using deterministic golden-section search;
- reports pre/post log-loss, multiclass Brier score, top-label ECE, maximum
  top-label calibration error, and reliability bins.

Temperature scaling changes probability sharpness but not the ordering of class
logits, so it does not change the argmax class. It is not a strategy optimizer.

## Walk-forward integration

Each outer expanding-window fold now reserves the model trainer's later
chronological holdout for calibration. Model weights and feature scaling are
fitted only on the earlier purged training rows. The reserved calibration
segment is used to estimate temperature. The fold's subsequent, non-overlapping
outer test block is transformed with that temperature and remains untouched
until scoring.

The fold report records the calibration sample count and fitted temperature.
A calibration holdout with fewer than 30 labelled observations is rejected.
This prevents using the outer test block to tune calibration.

## Interpretation and limitations

- Calibration-set metrics are diagnostics on the calibration partition, not
  independent proof of generalization.
- The outer walk-forward metrics are the relevant out-of-sample assessment.
- Calibration may worsen on later market regimes; report both Brier and
  log-loss and inspect reliability bins.
- A scalar temperature cannot correct class-specific bias or distribution shift.
- No calibration output is connected to Paper or Live order execution.
- No target accuracy, win rate, or profitability is promised.

## Verification

Tests cover improvement on a deterministic overconfident sample, probability
normalization, invalid input rejection, and the presence of a separate
calibration window in each walk-forward fold.
