"""Research-only temperature scaling and calibration diagnostics.

Calibration must use a chronological calibration partition that is separate
from both model fitting and the final untouched evaluation partition.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Sequence


class CalibrationError(ValueError):
    """Raised when calibration inputs or sample sizes are invalid."""


@dataclass(frozen=True)
class CalibrationBin:
    lower: float
    upper: float
    samples: int
    mean_confidence: float
    observed_accuracy: float


@dataclass(frozen=True)
class CalibrationReport:
    samples: int
    temperature: float
    log_loss_before: float
    log_loss_after: float
    brier_before: float
    brier_after: float
    ece_before: float
    ece_after: float
    max_error_before: float
    max_error_after: float
    bins_before: tuple[CalibrationBin, ...]
    bins_after: tuple[CalibrationBin, ...]


def _validate(probabilities: Sequence[Sequence[float]], labels: Sequence[int],
              min_samples: int, bins: int) -> tuple[tuple[tuple[float, float, float], ...], tuple[int, ...]]:
    if isinstance(min_samples, bool) or not isinstance(min_samples, int) or min_samples < 2:
        raise CalibrationError("min_samples must be an integer >= 2")
    if isinstance(bins, bool) or not isinstance(bins, int) or not 2 <= bins <= 20:
        raise CalibrationError("bins must be an integer in [2, 20]")
    if len(probabilities) != len(labels) or len(labels) < min_samples:
        raise CalibrationError("probabilities and labels must match and meet min_samples")
    rows = []
    actual = []
    for row, label in zip(probabilities, labels):
        if len(row) != 3:
            raise CalibrationError("each probability row must contain three classes")
        values = tuple(float(x) for x in row)
        if any(not math.isfinite(x) or x < 0 or x > 1 for x in values):
            raise CalibrationError("probabilities must be finite and in [0, 1]")
        if abs(sum(values) - 1.0) > 1e-6:
            raise CalibrationError("each probability row must sum to one")
        if isinstance(label, bool) or not isinstance(label, int) or label not in (0, 1, 2):
            raise CalibrationError("labels must be integer classes 0, 1, or 2")
        rows.append(values)
        actual.append(label)
    return tuple(rows), tuple(actual)


def apply_temperature(probabilities: Sequence[Sequence[float]], temperature: float):
    """Apply scalar temperature scaling to already-computed class probabilities."""
    t = float(temperature)
    if not math.isfinite(t) or not 0.05 <= t <= 20.0:
        raise CalibrationError("temperature must be finite and in [0.05, 20]")
    output = []
    for row in probabilities:
        if len(row) != 3:
            raise CalibrationError("each probability row must contain three classes")
        values = tuple(float(x) for x in row)
        if any(not math.isfinite(x) or x < 0 or x > 1 for x in values):
            raise CalibrationError("probabilities must be finite and in [0, 1]")
        if abs(sum(values) - 1.0) > 1e-6:
            raise CalibrationError("each probability row must sum to one")
        logits = [math.log(max(x, 1e-15)) / t for x in values]
        peak = max(logits)
        exp_values = [math.exp(x - peak) for x in logits]
        total = sum(exp_values)
        output.append(tuple(x / total for x in exp_values))
    return tuple(output)


def _log_loss(rows, labels):
    return -sum(math.log(max(row[label], 1e-15))
                for row, label in zip(rows, labels)) / len(labels)


def _brier(rows, labels):
    return sum(sum((row[k] - (1.0 if label == k else 0.0)) ** 2
                   for k in range(3))
               for row, label in zip(rows, labels)) / len(labels)


def _reliability(rows, labels, bin_count):
    grouped = [[] for _ in range(bin_count)]
    for row, label in zip(rows, labels):
        predicted = max(range(3), key=lambda k: row[k])
        confidence = row[predicted]
        index = min(bin_count - 1, int(confidence * bin_count))
        grouped[index].append((confidence, int(predicted == label)))
    result = []
    weighted_error = 0.0
    max_error = 0.0
    total = len(labels)
    for index, values in enumerate(grouped):
        if not values:
            continue
        mean_confidence = sum(x[0] for x in values) / len(values)
        accuracy = sum(x[1] for x in values) / len(values)
        error = abs(mean_confidence - accuracy)
        weighted_error += len(values) / total * error
        max_error = max(max_error, error)
        result.append(CalibrationBin(index / bin_count, (index + 1) / bin_count,
                                     len(values), mean_confidence, accuracy))
    return tuple(result), weighted_error, max_error


def fit_temperature(probabilities: Sequence[Sequence[float]], labels: Sequence[int],
                    *, min_samples: int = 50, bins: int = 10) -> CalibrationReport:
    """Fit one scalar on a dedicated chronological calibration set.

    A bounded deterministic golden-section search minimizes calibration-set
    multiclass log-loss. The returned metrics describe this same calibration
    partition; they are not an unbiased final test estimate.
    """
    rows, actual = _validate(probabilities, labels, min_samples, bins)
    before_loss = _log_loss(rows, actual)
    before_brier = _brier(rows, actual)
    before_bins, before_ece, before_max = _reliability(rows, actual, bins)

    def objective(log_temperature):
        temperature = math.exp(log_temperature)
        return _log_loss(apply_temperature(rows, temperature), actual)

    left, right = math.log(0.25), math.log(4.0)
    ratio = (math.sqrt(5.0) - 1.0) / 2.0
    x1 = right - ratio * (right - left)
    x2 = left + ratio * (right - left)
    f1, f2 = objective(x1), objective(x2)
    for _ in range(100):
        if f1 <= f2:
            right, x2, f2 = x2, x1, f1
            x1 = right - ratio * (right - left)
            f1 = objective(x1)
        else:
            left, x1, f1 = x1, x2, f2
            x2 = left + ratio * (right - left)
            f2 = objective(x2)
    candidates = (0.25, math.exp((left + right) / 2.0), 4.0)
    temperature = min(candidates, key=lambda value: objective(math.log(value)))
    after = apply_temperature(rows, temperature)
    after_bins, after_ece, after_max = _reliability(after, actual, bins)
    return CalibrationReport(
        len(actual), temperature, before_loss, _log_loss(after, actual),
        before_brier, _brier(after, actual), before_ece, after_ece,
        before_max, after_max, before_bins, after_bins)
