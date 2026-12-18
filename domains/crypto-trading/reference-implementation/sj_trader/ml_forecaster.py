"""Research-only, chronological three-class ML forecaster for BTCIRT candles.

Pure Python implementation: no network, no exchange credentials, no order route.
The output is an advisory forecast, never a trade instruction.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
import math
from typing import Sequence

from .indicators import Candle


class ForecastError(ValueError):
    pass


CLASSES = ("down", "flat", "up")
FEATURE_NAMES = (
    "return_1", "return_3", "return_6", "return_12",
    "volatility_12", "range_pct", "body_pct", "volume_ratio_20",
)


@dataclass(frozen=True)
class Forecast:
    label: str
    probabilities: tuple[float, float, float]
    confidence: float
    model_version: str
    trained_samples: int
    test_samples: int
    dataset_sha256: str


@dataclass(frozen=True)
class ModelReport:
    model: "ChronologicalSoftmaxModel"
    train_samples: int
    test_samples: int
    accuracy: float
    balanced_accuracy: float
    multiclass_brier: float
    log_loss: float
    class_counts: tuple[int, int, int]
    test_start_ms: int
    test_end_ms: int
    dataset_sha256: str


def _finite(value, label):
    result = float(value)
    if not math.isfinite(result):
        raise ForecastError(f"{label} must be finite")
    return result


def _softmax(logits):
    peak = max(logits)
    values = [math.exp(max(-60.0, min(60.0, x - peak))) for x in logits]
    total = sum(values)
    return [x / total for x in values]


def _features(candles: Sequence[Candle], index: int):
    window = candles[index - 20:index + 1]
    closes = [_finite(c.close, "close") for c in window]
    opens = [_finite(c.open, "open") for c in window]
    highs = [_finite(c.high, "high") for c in window]
    lows = [_finite(c.low, "low") for c in window]
    volumes = [_finite(c.volume, "volume") for c in window]
    if any(x <= 0 for x in closes) or any(x < 0 for x in volumes):
        raise ForecastError("prices must be positive and volumes nonnegative")
    returns = [math.log(b / a) for a, b in zip(closes, closes[1:])]
    last = closes[-1]
    mean_return = sum(returns[-12:]) / 12
    variance = sum((x - mean_return) ** 2 for x in returns[-12:]) / 12
    mean_volume = sum(volumes[-20:]) / 20
    features = (
        math.log(closes[-1] / closes[-2]),
        math.log(closes[-1] / closes[-4]),
        math.log(closes[-1] / closes[-7]),
        math.log(closes[-1] / closes[-13]),
        math.sqrt(variance),
        (highs[-1] - lows[-1]) / last,
        (closes[-1] - opens[-1]) / last,
        volumes[-1] / mean_volume if mean_volume > 0 else 0.0,
    )
    if not all(math.isfinite(x) for x in features):
        raise ForecastError("non-finite feature encountered")
    return features


def _dataset_digest(candles):
    payload = [[c.timestamp_ms, str(c.open), str(c.high), str(c.low),
                str(c.close), str(c.volume)] for c in candles]
    return hashlib.sha256(json.dumps(payload, separators=(",", ":")).encode()).hexdigest()


class ChronologicalSoftmaxModel:
    """Three-class regularized logistic model with train-only scaling."""

    VERSION = "sj-softmax-3class-v1"

    def __init__(self, means, scales, weights, bias, horizon, edge_bps,
                 trained_samples, test_samples, dataset_sha256):
        self.means = tuple(means)
        self.scales = tuple(scales)
        self.weights = tuple(tuple(row) for row in weights)
        self.bias = tuple(bias)
        self.horizon = int(horizon)
        self.edge_bps = float(edge_bps)
        self.trained_samples = int(trained_samples)
        self.test_samples = int(test_samples)
        self.dataset_sha256 = str(dataset_sha256)

    def probabilities_for_features(self, features):
        if len(features) != len(FEATURE_NAMES) or not all(math.isfinite(float(x)) for x in features):
            raise ForecastError("invalid feature vector")
        z = [(float(features[i]) - self.means[i]) / self.scales[i] for i in range(len(features))]
        return tuple(_softmax([
            self.bias[k] + sum(self.weights[k][j] * z[j] for j in range(len(z)))
            for k in range(3)
        ]))

    def features(self, candles: Sequence[Candle]):
        """Return the causal feature vector for the latest supplied candle."""
        if len(candles) < 21:
            raise ForecastError("at least 21 candles are required for prediction")
        return _features(candles, len(candles) - 1)

    def probabilities(self, candles: Sequence[Candle]):
        return self.probabilities_for_features(self.features(candles))

    def predict(self, candles: Sequence[Candle], *, min_confidence=0.55):
        if not 0.34 <= min_confidence <= 0.95:
            raise ForecastError("min_confidence must be between 0.34 and 0.95")
        p = self.probabilities(candles)
        best = max(range(3), key=lambda k: p[k])
        label = CLASSES[best] if p[best] >= min_confidence else "uncertain"
        return Forecast(label, p, p[best], self.VERSION, self.trained_samples,
                        self.test_samples, self.dataset_sha256)


def train_chronological_model(candles: Sequence[Candle], *, interval_ms: int,
                              horizon: int = 3, edge_bps: float = 12.0,
                              train_fraction: float = 0.70,
                              epochs: int = 500, learning_rate: float = 0.08,
                              l2: float = 0.01, max_training_samples: int = 10000) -> ModelReport:
    """Fit on the earlier segment and evaluate once on a later untouched segment.

    Labels use the close at i+horizon; training rows whose target crosses the
    chronological split are purged. No random shuffle is performed.
    """
    data = tuple(candles)
    if len(data) < 250:
        raise ForecastError("at least 250 candles are required")
    if interval_ms <= 0 or horizon < 1 or horizon > 12:
        raise ForecastError("invalid interval or forecast horizon")
    if not 0.60 <= train_fraction <= 0.85:
        raise ForecastError("train_fraction must be between 0.60 and 0.85")
    if not 1 <= epochs <= 5000 or not 0 < learning_rate <= 1 or not 0 <= l2 <= 1:
        raise ForecastError("invalid optimizer configuration")
    if isinstance(max_training_samples, bool) or not isinstance(max_training_samples, int) or max_training_samples < 100:
        raise ForecastError("max_training_samples must be at least 100")
    if not math.isfinite(edge_bps) or not 0 < edge_bps <= 500:
        raise ForecastError("edge_bps must be finite and in (0, 500]")
    if any(not isinstance(c, Candle) for c in data):
        raise ForecastError("all records must be Candle instances")
    if any(b.timestamp_ms - a.timestamp_ms != interval_ms
           for a, b in zip(data, data[1:])):
        raise ForecastError("input candles must be contiguous and gap-free")
    if any(c.timestamp_ms % interval_ms for c in data):
        raise ForecastError("candle timestamps must align to interval")
    split = int(len(data) * train_fraction)
    threshold = edge_bps / 10000.0
    digest = _dataset_digest(data)
    train_x, train_y = [], []
    test_x, test_y, test_times = [], [], []
    for i in range(20, len(data) - horizon):
        future_return = math.log(_finite(data[i + horizon].close, "future close") /
                                 _finite(data[i].close, "decision close"))
        label = 0 if future_return < -threshold else 2 if future_return > threshold else 1
        row = _features(data, i)
        if i + horizon < split:
            train_x.append(row)
            train_y.append(label)
        elif i >= split:
            test_x.append(row)
            test_y.append(label)
            test_times.append(data[i].timestamp_ms)
    if len(train_x) < 100 or len(test_x) < 30:
        raise ForecastError("insufficient purged train/test samples")
    if len(train_x) > max_training_samples:
        # Deterministic evenly spaced chronological sample; never shuffle time.
        selected = [round(i * (len(train_x) - 1) / (max_training_samples - 1))
                    for i in range(max_training_samples)]
        train_x = [train_x[i] for i in selected]
        train_y = [train_y[i] for i in selected]
    counts = tuple(train_y.count(k) for k in range(3))
    if min(counts) < 10:
        raise ForecastError("each training class must contain at least 10 samples")

    dimensions = len(FEATURE_NAMES)
    means = [sum(row[j] for row in train_x) / len(train_x) for j in range(dimensions)]
    scales = []
    for j in range(dimensions):
        variance = sum((row[j] - means[j]) ** 2 for row in train_x) / len(train_x)
        scales.append(max(math.sqrt(variance), 1e-8))
    x_train = [[(row[j] - means[j]) / scales[j] for j in range(dimensions)]
               for row in train_x]
    weights = [[0.0] * dimensions for _ in range(3)]
    bias = [0.0] * 3
    n = len(x_train)
    for _ in range(epochs):
        grad_w = [[0.0] * dimensions for _ in range(3)]
        grad_b = [0.0] * 3
        for row, label in zip(x_train, train_y):
            p = _softmax([bias[k] + sum(weights[k][j] * row[j]
                                       for j in range(dimensions)) for k in range(3)])
            for k in range(3):
                error = p[k] - (1.0 if label == k else 0.0)
                grad_b[k] += error
                for j in range(dimensions):
                    grad_w[k][j] += error * row[j]
        for k in range(3):
            bias[k] -= learning_rate * grad_b[k] / n
            for j in range(dimensions):
                grad = grad_w[k][j] / n + l2 * weights[k][j]
                weights[k][j] -= learning_rate * grad

    model = ChronologicalSoftmaxModel(means, scales, weights, bias, horizon,
        edge_bps, len(train_x), len(test_x), digest)
    probabilities = [model.probabilities_for_features(_features(data, i))
                     for i in range(split, len(data)-horizon)]
    # Keep metrics aligned with actual test rows (first 20 test indices are not used).
    if len(probabilities) != len(test_y):
        raise ForecastError("internal chronological test alignment failure")
    predictions = [max(range(3), key=lambda k: p[k]) for p in probabilities]
    accuracy = sum(a == b for a, b in zip(predictions, test_y)) / len(test_y)
    recalls = []
    for k in range(3):
        indices = [i for i, y in enumerate(test_y) if y == k]
        if indices:
            recalls.append(sum(predictions[i] == k for i in indices) / len(indices))
    brier = sum(sum((p[k] - (1.0 if y == k else 0.0)) ** 2
                    for k in range(3)) for p, y in zip(probabilities, test_y)) / len(test_y)
    loss = -sum(math.log(max(p[y], 1e-12)) for p, y in zip(probabilities, test_y)) / len(test_y)
    return ModelReport(model, len(train_x), len(test_x), accuracy,
        sum(recalls) / len(recalls), brier, loss, counts,
        test_times[0], test_times[-1], digest)
