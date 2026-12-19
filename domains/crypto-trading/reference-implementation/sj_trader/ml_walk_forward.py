"""Expanding-window, purged walk-forward evaluation for the BTCIRT ML baseline.
Each fold fits only on history strictly before its test block. No network,
credentials, Paper execution or live-order route.
"""
from __future__ import annotations
from dataclasses import dataclass
import hashlib
import math
from typing import Sequence
from .indicators import Candle
from .ml_forecaster import ForecastError, train_chronological_model, _dataset_digest, _features
from .probability_calibration import fit_temperature, apply_temperature

@dataclass(frozen=True)
class WalkForwardFold:
    train_end_ms: int
    test_start_ms: int
    test_end_ms: int
    train_samples: int
    test_samples: int
    accuracy: float
    balanced_accuracy: float
    always_flat_accuracy: float
    majority_class_accuracy: float
    brier_score: float
    log_loss: float
    class_counts: tuple[int, int, int]
    calibration_samples: int
    calibration_temperature: float

@dataclass(frozen=True)
class WalkForwardReport:
    folds: tuple[WalkForwardFold, ...]
    predictions: int
    accuracy: float
    balanced_accuracy: float
    always_flat_accuracy: float
    majority_class_accuracy: float
    brier_score: float
    log_loss: float
    dataset_sha256: str
    eligible: bool
    blockers: tuple[str, ...]

def evaluate_expanding_walk_forward(candles: Sequence[Candle], *, interval_ms: int,
        horizon: int = 3, edge_bps: float = 12.0, min_train_candles: int = 350,
        test_block_candles: int = 100, max_folds: int = 5, epochs: int = 250) -> WalkForwardReport:
    """Fit on expanding prefixes and score sequential, non-overlapping future blocks."""
    data = tuple(candles)
    if interval_ms <= 0 or not 1 <= horizon <= 12:
        raise ForecastError("invalid interval or horizon")
    if min_train_candles < 250 or test_block_candles < 30 or max_folds < 1:
        raise ForecastError("invalid walk-forward fold configuration")
    if not 1 <= epochs <= 5000:
        raise ForecastError("invalid epochs")
    if len(data) < min_train_candles + test_block_candles + horizon:
        raise ForecastError("insufficient candles for an outer walk-forward fold")
    if any(b.timestamp_ms - a.timestamp_ms != interval_ms for a, b in zip(data, data[1:])):
        raise ForecastError("walk-forward history must be contiguous and gap-free")
    first_test = max(min_train_candles, len(data) - max_folds * test_block_candles - horizon)
    folds, all_probs, all_labels = [], [], []
    cursor = first_test
    while cursor + horizon < len(data) and len(folds) < max_folds:
        fit_data = data[:cursor]
        test_end = min(cursor + test_block_candles, len(data) - horizon)
        if test_end - cursor < 30:
            break
        fitted = train_chronological_model(fit_data, interval_ms=interval_ms, horizon=horizon,
            edge_bps=edge_bps, train_fraction=0.85, epochs=epochs, max_training_samples=10000)
        probs, labels, counts = [], [], [0, 0, 0]
        threshold = edge_bps / 10000.0
        calibration_probs, calibration_labels = [], []
        calibration_split = int(len(fit_data) * 0.85)
        for calibration_index in range(calibration_split, len(fit_data) - horizon):
            calibration_probs.append(fitted.model.probabilities_for_features(
                _features(fit_data, calibration_index)))
            calibration_return = math.log(
                float(fit_data[calibration_index + horizon].close) /
                float(fit_data[calibration_index].close))
            calibration_labels.append(0 if calibration_return < -threshold else
                                      2 if calibration_return > threshold else 1)
        calibration = fit_temperature(
            calibration_probs, calibration_labels, min_samples=30, bins=10)
        for i in range(cursor, test_end):
            raw_probability = fitted.model.probabilities_for_features(_features(data, i))
            p = apply_temperature((raw_probability,), calibration.temperature)[0]
            future_return = math.log(float(data[i + horizon].close) / float(data[i].close))
            label = 0 if future_return < -threshold else 2 if future_return > threshold else 1
            probs.append(p); labels.append(label); counts[label] += 1
        pred = [max(range(3), key=lambda k: p[k]) for p in probs]
        acc = sum(a == b for a, b in zip(pred, labels)) / len(labels)
        recalls = [sum(pred[j] == k for j, y in enumerate(labels) if y == k) / labels.count(k)
                   for k in range(3) if k in labels]
        brier = sum(sum((p[k] - (1.0 if y == k else 0.0)) ** 2 for k in range(3))
                    for p, y in zip(probs, labels)) / len(labels)
        loss = -sum(math.log(max(p[y], 1e-12)) for p, y in zip(probs, labels)) / len(labels)
        folds.append(WalkForwardFold(fit_data[-1].timestamp_ms, data[cursor].timestamp_ms,
            data[test_end - 1].timestamp_ms, fitted.train_samples, len(labels), acc,
            sum(recalls) / len(recalls), labels.count(1) / len(labels),
            max(counts) / len(labels), brier, loss,
            tuple(counts), calibration.samples, calibration.temperature))
        all_probs.extend(probs); all_labels.extend(labels); cursor = test_end
    if not folds:
        raise ForecastError("no valid outer walk-forward folds were produced")
    pred = [max(range(3), key=lambda k: p[k]) for p in all_probs]
    recalls = [sum(pred[j] == k for j, y in enumerate(all_labels) if y == k) / all_labels.count(k)
               for k in range(3) if k in all_labels]
    accuracy = sum(a == b for a, b in zip(pred, all_labels)) / len(all_labels)
    balanced = sum(recalls) / len(recalls)
    flat = all_labels.count(1) / len(all_labels)
    majority = max(all_labels.count(k) for k in range(3)) / len(all_labels)
    brier = sum(sum((p[k] - (1.0 if y == k else 0.0)) ** 2 for k in range(3))
                for p, y in zip(all_probs, all_labels)) / len(all_labels)
    loss = -sum(math.log(max(p[y], 1e-12)) for p, y in zip(all_probs, all_labels)) / len(all_labels)
    blockers = []
    if len(folds) < 3: blockers.append("fewer_than_3_outer_folds")
    if len(all_labels) < 300: blockers.append("fewer_than_300_out_of_sample_predictions")
    if balanced <= 1 / 3: blockers.append("balanced_accuracy_not_above_chance")
    if accuracy <= flat: blockers.append("does_not_beat_always_flat_accuracy")
    if accuracy <= majority: blockers.append("does_not_beat_majority_class_accuracy")
    folds_beating_majority = sum(f.accuracy > f.majority_class_accuracy for f in folds)
    minimum_folds_beating_majority = max(2, math.ceil(len(folds) * 0.60))
    if folds_beating_majority < minimum_folds_beating_majority:
        blockers.append("too_few_folds_beat_majority_class_baseline")
    digest = _dataset_digest(data)
    return WalkForwardReport(tuple(folds), len(all_labels), accuracy, balanced, flat,
        majority, brier, loss, digest, not blockers, tuple(blockers))