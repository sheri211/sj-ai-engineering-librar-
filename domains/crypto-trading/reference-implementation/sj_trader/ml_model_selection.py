"""Nested chronological model selection for BTCIRT research.

Hyperparameters are selected only from an inner chronological validation slice
inside each outer training window. Outer test candles are never used for tuning.
Includes strong non-ML baselines and a grid of regularized softmax candidates.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
import random
from typing import Sequence

from .indicators import Candle
from .ml_forecaster import ForecastError, _features, train_chronological_model


@dataclass(frozen=True)
class CandidateScore:
    name: str
    learning_rate: float
    l2: float
    epochs: int
    inner_balanced_accuracy: float
    inner_log_loss: float


@dataclass(frozen=True)
class NestedFold:
    train_end_ms: int
    test_start_ms: int
    test_end_ms: int
    selected_model: str
    candidate_scores: tuple[CandidateScore, ...]
    selected_accuracy: float
    selected_balanced_accuracy: float
    majority_accuracy: float
    always_flat_accuracy: float
    momentum_accuracy: float
    selected_log_loss: float
    selected_brier: float
    predictions: int


@dataclass(frozen=True)
class NestedSelectionReport:
    folds: tuple[NestedFold, ...]
    selected_accuracy: float
    selected_balanced_accuracy: float
    majority_accuracy: float
    always_flat_accuracy: float
    momentum_accuracy: float
    selected_log_loss: float
    selected_brier: float
    dataset_sha256: str
    baseline_block_bootstrap_lower_bounds: tuple[tuple[str, float], ...]
    eligible: bool
    blockers: tuple[str, ...]


def _block_bootstrap_lower_bound(differences, *, block_size: int, samples: int = 1000,
                                 alpha: float = 0.05 / 3, seed: int = 1729) -> float:
    """One-sided paired moving-block bootstrap lower bound for accuracy edge."""
    values = tuple(float(value) for value in differences)
    if not values or block_size < 1 or samples < 100 or not 0 < alpha < 0.5:
        raise ValueError("invalid block-bootstrap inputs")
    block_size = min(block_size, len(values))
    rng = random.Random(seed)
    means = []
    for _ in range(samples):
        draw = []
        while len(draw) < len(values):
            start = rng.randrange(0, len(values) - block_size + 1)
            draw.extend(values[start:start + block_size])
        means.append(sum(draw[:len(values)]) / len(values))
    means.sort()
    return means[max(0, min(len(means) - 1, math.floor(alpha * (len(means) - 1))))]


class GaussianNBModel:
    """Small dependency-free Gaussian Naive Bayes classifier."""
    def __init__(self, means, variances, priors):
        self.means = means
        self.variances = variances
        self.priors = priors

    def probabilities_for_features(self, features):
        logs = []
        for klass in range(3):
            value = math.log(max(self.priors[klass], 1e-12))
            for j, x in enumerate(features):
                variance = self.variances[klass][j]
                value -= 0.5 * (math.log(2 * math.pi * variance)
                    + ((float(x) - self.means[klass][j]) ** 2) / variance)
            logs.append(value)
        peak = max(logs)
        exps = [math.exp(v - peak) for v in logs]
        total = sum(exps)
        return tuple(v / total for v in exps)


def _fit_gaussian_nb(candles, *, split, horizon, edge_bps, var_smoothing):
    train_rows = [(i, _features(candles, i), _label(candles, i, horizon, edge_bps))
                  for i in range(20, split - horizon)]
    valid_rows = [(i, _features(candles, i), _label(candles, i, horizon, edge_bps))
                  for i in range(split, len(candles) - horizon)]
    if not train_rows or not valid_rows:
        raise ForecastError("GaussianNB inner split has insufficient samples")
    dimensions = len(train_rows[0][1])
    grouped = {k: [] for k in range(3)}
    for _, row, label in train_rows:
        grouped[label].append(row)
    if min(len(grouped[k]) for k in range(3)) < 10:
        raise ForecastError("GaussianNB requires at least 10 training samples per class")
    global_variance = []
    for j in range(dimensions):
        values = [row[j] for _, row, _ in train_rows]
        mean = sum(values) / len(values)
        global_variance.append(sum((v - mean) ** 2 for v in values) / len(values))
    floor = max(max(global_variance), 1e-12) * var_smoothing
    means, variances, priors = [], [], []
    for klass in range(3):
        rows = grouped[klass]
        mu = [sum(row[j] for row in rows) / len(rows) for j in range(dimensions)]
        var = [max(sum((row[j] - mu[j]) ** 2 for row in rows) / len(rows), floor)
               for j in range(dimensions)]
        means.append(tuple(mu))
        variances.append(tuple(var))
        priors.append(len(rows) / len(train_rows))
    model = GaussianNBModel(tuple(means), tuple(variances), tuple(priors))
    probs = [model.probabilities_for_features(row) for _, row, _ in valid_rows]
    labels = [label for _, _, label in valid_rows]
    predictions = [max(range(3), key=lambda k: p[k]) for p in probs]
    acc, bal, loss, _ = _metrics(labels, predictions, probs)
    return model, acc, bal, loss


class DecisionTreeModel:
    """Small dependency-free CART classifier with smoothed leaf probabilities."""
    def __init__(self, root):
        self.root = root

    def probabilities_for_features(self, features):
        node = self.root
        while "probabilities" not in node:
            node = node["left"] if float(features[node["feature"]]) <= node["threshold"] else node["right"]
        return node["probabilities"]


def _gini(counts):
    total = sum(counts)
    if total <= 0:
        return 0.0
    return 1.0 - sum((count / total) ** 2 for count in counts)


def _fit_decision_tree(candles, *, split, horizon, edge_bps, max_depth, min_leaf):
    rows = [(_features(candles, i), _label(candles, i, horizon, edge_bps))
            for i in range(20, split - horizon)]
    valid = [(_features(candles, i), _label(candles, i, horizon, edge_bps))
             for i in range(split, len(candles) - horizon)]
    if not rows or not valid:
        raise ForecastError("decision-tree inner split has insufficient samples")
    dimensions = len(rows[0][0])

    def leaf(labels):
        counts = [labels.count(k) for k in range(3)]
        total = sum(counts) + 3.0
        return {"probabilities": tuple((count + 1.0) / total for count in counts)}

    def build(samples, depth):
        labels = [label for _, label in samples]
        if depth >= max_depth or len(samples) < 2 * min_leaf or len(set(labels)) == 1:
            return leaf(labels)
        parent_impurity = _gini([labels.count(k) for k in range(3)])
        best = None
        for feature in range(dimensions):
            values = sorted(set(row[feature] for row, _ in samples))
            if len(values) < 2:
                continue
            # Bound search cost and reduce unstable near-duplicate thresholds.
            positions = sorted(set(int(i * (len(values) - 1) / 16) for i in range(1, 16)))
            thresholds = [(values[p] + values[p + 1]) / 2 for p in positions if p + 1 < len(values)]
            for threshold in thresholds:
                left = [item for item in samples if item[0][feature] <= threshold]
                right = [item for item in samples if item[0][feature] > threshold]
                if len(left) < min_leaf or len(right) < min_leaf:
                    continue
                left_counts = [sum(label == k for _, label in left) for k in range(3)]
                right_counts = [sum(label == k for _, label in right) for k in range(3)]
                weighted = (len(left) * _gini(left_counts) + len(right) * _gini(right_counts)) / len(samples)
                gain = parent_impurity - weighted
                candidate = (gain, -feature, -threshold, feature, threshold, left, right)
                if best is None or candidate[:3] > best[:3]:
                    best = candidate
        if best is None or best[0] <= 1e-10:
            return leaf(labels)
        _, _, _, feature, threshold, left, right = best
        return {"feature": feature, "threshold": threshold,
                "left": build(left, depth + 1), "right": build(right, depth + 1)}

    model = DecisionTreeModel(build(rows, 0))
    probabilities = [model.probabilities_for_features(row) for row, _ in valid]
    labels = [label for _, label in valid]
    predictions = [max(range(3), key=lambda k: p[k]) for p in probabilities]
    _, balanced, loss, _ = _metrics(labels, predictions, probabilities)
    return model, balanced, loss


def _label(candles, index, horizon, edge_bps):
    change = math.log(float(candles[index + horizon].close) / float(candles[index].close))
    edge = edge_bps / 10000.0
    return 0 if change < -edge else 2 if change > edge else 1


def _metrics(labels, predictions, probabilities):
    n = len(labels)
    accuracy = sum(a == b for a, b in zip(labels, predictions)) / n
    recalls = [sum(predictions[i] == k for i, y in enumerate(labels) if y == k) / labels.count(k)
               for k in range(3) if k in labels]
    balanced = sum(recalls) / len(recalls)
    loss = -sum(math.log(max(p[y], 1e-12)) for p, y in zip(probabilities, labels)) / n
    brier = sum(sum((p[k] - (1.0 if y == k else 0.0)) ** 2 for k in range(3))
                for p, y in zip(probabilities, labels)) / n
    return accuracy, balanced, loss, brier


def evaluate_nested_model_selection(candles: Sequence[Candle], *, interval_ms: int,
        horizon: int = 3, edge_bps: float = 12.0, min_train_candles: int = 500,
        test_block_candles: int = 100, max_folds: int = 5,
        max_training_samples: int = 2500) -> NestedSelectionReport:
    data = tuple(candles)
    if interval_ms <= 0 or not 1 <= horizon <= 12 or not 0 < edge_bps <= 500:
        raise ForecastError("invalid interval, horizon or edge")
    if min_train_candles < 350 or test_block_candles < 30 or max_folds < 3:
        raise ForecastError("nested selection requires >=350 train candles, >=30 test candles and 3 folds")
    if isinstance(max_training_samples, bool) or not isinstance(max_training_samples, int) or max_training_samples < 100:
        raise ForecastError("max_training_samples must be an integer >=100")
    if len(data) < min_train_candles + max_folds * test_block_candles + horizon:
        raise ForecastError("insufficient candles for nested outer folds")
    if any(b.timestamp_ms - a.timestamp_ms != interval_ms for a, b in zip(data, data[1:])):
        raise ForecastError("nested selection requires contiguous gap-free candles")

    # The candidate grid is deliberately compact and deterministic.
    grid = ((0.04, 0.001), (0.04, 0.01), (0.08, 0.001),
            (0.08, 0.01), (0.12, 0.001), (0.12, 0.01))
    first_test = len(data) - max_folds * test_block_candles - horizon
    cursor = max(min_train_candles, first_test)
    folds = []
    aggregate = {key: [] for key in ("labels", "selected", "majority", "flat", "momentum",
                                     "probabilities")}
    while cursor + horizon < len(data) and len(folds) < max_folds:
        train = data[:cursor]
        end = min(cursor + test_block_candles, len(data) - horizon)
        indices = list(range(20, len(train) - horizon))
        train_labels = [_label(train, i, horizon, edge_bps) for i in indices]
        counts = [train_labels.count(k) for k in range(3)]
        if min(counts) < 10:
            raise ForecastError("each outer training class must contain at least 10 examples")
        candidate_scores = []
        candidate_models = []
        for learning_rate, l2 in grid:
            fitted = train_chronological_model(train, interval_ms=interval_ms,
                horizon=horizon, edge_bps=edge_bps, train_fraction=0.80,
                epochs=160, learning_rate=learning_rate, l2=l2,
                max_training_samples=max_training_samples)
            score = CandidateScore(
                f"softmax_lr{learning_rate:g}_l2{l2:g}", learning_rate, l2, 160,
                fitted.balanced_accuracy, fitted.log_loss)
            candidate_scores.append(score)
            candidate_models.append(fitted.model)
        inner_split = int(len(train) * 0.80)
        for smoothing in (1e-8, 1e-6, 1e-4):
            model_nb, _, nb_balanced, nb_loss = _fit_gaussian_nb(
                train, split=inner_split, horizon=horizon, edge_bps=edge_bps,
                var_smoothing=smoothing)
            candidate_scores.append(CandidateScore(
                f"gaussian_nb_smoothing{smoothing:g}", 0.0, smoothing, 0,
                nb_balanced, nb_loss))
            candidate_models.append(model_nb)
        for depth in (2, 3, 4):
            for min_leaf in (10, 20):
                tree_model, tree_balanced, tree_loss = _fit_decision_tree(
                    train, split=inner_split, horizon=horizon, edge_bps=edge_bps,
                    max_depth=depth, min_leaf=min_leaf)
                candidate_scores.append(CandidateScore(
                    f"decision_tree_depth{depth}_minleaf{min_leaf}",
                    0.0, float(min_leaf), depth, tree_balanced, tree_loss))
                candidate_models.append(tree_model)
        # Lexicographic selection: balanced accuracy first, log-loss as tie-breaker.
        best_index = max(range(len(candidate_scores)), key=lambda i: (
            candidate_scores[i].inner_balanced_accuracy,
            -candidate_scores[i].inner_log_loss))
        model = candidate_models[best_index]
        test_indices = list(range(cursor, end))
        labels = [_label(data, i, horizon, edge_bps) for i in test_indices]
        probs = [model.probabilities_for_features(_features(data, i)) for i in test_indices]
        selected = [max(range(3), key=lambda k: p[k]) for p in probs]
        majority_class = max(range(3), key=lambda k: counts[k])
        majority = [majority_class] * len(labels)
        flat = [1] * len(labels)
        momentum = []
        for i in test_indices:
            momentum_return = math.log(float(data[i].close) / float(data[i - 3].close))
            momentum.append(2 if momentum_return > 0 else 0 if momentum_return < 0 else 1)
        acc, bal, loss, brier = _metrics(labels, selected, probs)
        majority_acc = sum(a == b for a, b in zip(labels, majority)) / len(labels)
        flat_acc = sum(a == b for a, b in zip(labels, flat)) / len(labels)
        momentum_acc = sum(a == b for a, b in zip(labels, momentum)) / len(labels)
        folds.append(NestedFold(train[-1].timestamp_ms, data[cursor].timestamp_ms,
            data[end - 1].timestamp_ms, candidate_scores[best_index].name,
            tuple(candidate_scores), acc, bal, majority_acc, flat_acc,
            momentum_acc, loss, brier, len(labels)))
        aggregate["labels"].extend(labels)
        aggregate["selected"].extend(selected)
        aggregate["majority"].extend(majority)
        aggregate["flat"].extend(flat)
        aggregate["momentum"].extend(momentum)
        aggregate["probabilities"].extend(probs)
        cursor = end

    labels = aggregate["labels"]
    probs = aggregate["probabilities"]
    selected_metrics = _metrics(labels, aggregate["selected"], probs)
    def baseline_accuracy(name):
        return sum(a == b for a, b in zip(labels, aggregate[name])) / len(labels)
    blockers = []
    if len(folds) < 3: blockers.append("fewer_than_3_outer_folds")
    if selected_metrics[1] <= 1 / 3: blockers.append("balanced_accuracy_not_above_chance")
    baseline_names = ("majority", "flat", "momentum")
    baseline_lower_bounds = []
    selected_predictions = aggregate["selected"]
    for baseline_name in baseline_names:
        differences = [
            int(selected == label) - int(baseline == label)
            for selected, baseline, label in zip(
                selected_predictions, aggregate[baseline_name], labels)
        ]
        lower = _block_bootstrap_lower_bound(
            differences, block_size=max(24, horizon * 8))
        baseline_lower_bounds.append((baseline_name, lower))
        if lower <= 0:
            blockers.append(f"no_robust_accuracy_edge_vs_{baseline_name}")
    folds_beating = sum(f.selected_accuracy > max(f.majority_accuracy,
        f.always_flat_accuracy, f.momentum_accuracy) for f in folds)
    if folds_beating < max(2, math.ceil(len(folds) * 0.60)):
        blockers.append("too_few_outer_folds_beat_all_baselines")
    from .ml_forecaster import _dataset_digest
    return NestedSelectionReport(tuple(folds), selected_metrics[0], selected_metrics[1],
        baseline_accuracy("majority"), baseline_accuracy("flat"),
        baseline_accuracy("momentum"), selected_metrics[2], selected_metrics[3],
        _dataset_digest(data), tuple(baseline_lower_bounds), not blockers, tuple(blockers))
