"""Post-hoc regime-aware evaluation for strictly out-of-sample forecasts.

This module never trains a model or places orders. Callers must supply predictions
created before their corresponding outcomes became available.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Sequence

from .regimes import MarketRegime, RegimePoint


class RegimeEvaluationError(ValueError):
    """Raised when forecast/outcome/regime inputs are inconsistent."""


@dataclass(frozen=True)
class RegimeSlice:
    regime: str
    samples: int
    acted: int
    abstained: int
    coverage: float
    accuracy_when_acted: float | None
    balanced_accuracy_when_acted: float | None
    always_flat_accuracy: float
    brier_score: float
    log_loss: float


@dataclass(frozen=True)
class RegimeEvaluationReport:
    samples: int
    confidence_threshold: float
    slices: tuple[RegimeSlice, ...]
    total_acted: int
    total_abstained: int
    overall_coverage: float


def evaluate_by_regime(
    probabilities: Sequence[Sequence[float]],
    actual_classes: Sequence[int],
    regimes: Sequence[RegimePoint],
    *,
    confidence_threshold: float = 0.55,
) -> RegimeEvaluationReport:
    """Evaluate causal regime buckets and abstention coverage on OOS predictions.

    A prediction is counted as "acted" only when its maximum class probability
    meets the configured threshold. This is a research diagnostic, not an order
    recommendation. Brier/log-loss include all forecasts, including abstentions.
    """
    if not math.isfinite(confidence_threshold) or not (1.0 / 3.0 <= confidence_threshold <= 1.0):
        raise RegimeEvaluationError("confidence_threshold must be finite and in [1/3, 1]")
    if not probabilities or len(probabilities) != len(actual_classes) or len(probabilities) != len(regimes):
        raise RegimeEvaluationError("probabilities, labels and regimes must be non-empty and aligned")

    grouped: dict[str, list[tuple[tuple[float, float, float], int, bool]]] = {}
    for row, label, point in zip(probabilities, actual_classes, regimes):
        if len(row) != 3:
            raise RegimeEvaluationError("each probability row must have three classes")
        p = tuple(float(value) for value in row)
        if any(not math.isfinite(value) or value < 0.0 or value > 1.0 for value in p):
            raise RegimeEvaluationError("probabilities must be finite and in [0, 1]")
        if abs(sum(p) - 1.0) > 1e-6:
            raise RegimeEvaluationError("probabilities must sum to one")
        if isinstance(label, bool) or not isinstance(label, int) or label not in (0, 1, 2):
            raise RegimeEvaluationError("actual classes must be integers 0, 1 or 2")
        if not isinstance(point, RegimePoint) or not isinstance(point.regime, MarketRegime):
            raise RegimeEvaluationError("each regime must be a valid RegimePoint")
        confidence = max(p)
        key = point.regime.value
        grouped.setdefault(key, []).append((p, label, confidence >= confidence_threshold))

    slices = []
    total_acted = 0
    total = len(probabilities)
    for name in sorted(grouped):
        rows = grouped[name]
        acted = [(p, y) for p, y, take in rows if take]
        predictions = [max(range(3), key=lambda k: p[k]) for p, _ in acted]
        labels = [y for _, y in acted]
        recalls = [
            sum(predictions[i] == klass for i, actual in enumerate(labels) if actual == klass) / labels.count(klass)
            for klass in range(3) if klass in labels
        ]
        accuracy = (sum(pred == actual for pred, actual in zip(predictions, labels)) / len(labels)
                    if labels else None)
        balanced = sum(recalls) / len(recalls) if recalls else None
        brier = sum(
            sum((p[k] - (1.0 if y == k else 0.0)) ** 2 for k in range(3))
            for p, y, _ in rows
        ) / len(rows)
        loss = -sum(math.log(max(p[y], 1e-15)) for p, y, _ in rows) / len(rows)
        count = len(rows)
        total_acted += len(acted)
        slices.append(RegimeSlice(
            regime=name, samples=count, acted=len(acted), abstained=count-len(acted),
            coverage=len(acted)/count, accuracy_when_acted=accuracy,
            balanced_accuracy_when_acted=balanced,
            always_flat_accuracy=sum(y == 1 for _, y, _ in rows)/count,
            brier_score=brier, log_loss=loss,
        ))

    return RegimeEvaluationReport(
        samples=total, confidence_threshold=confidence_threshold,
        slices=tuple(slices), total_acted=total_acted,
        total_abstained=total-total_acted, overall_coverage=total_acted/total,
    )
