"""Closed-candle forecast tracking and delayed outcome resolution.

Local-only: no exchange credentials or order routes. Candle timestamps are
interval starts; a horizon-H label matures after the target candle closes.
"""
from __future__ import annotations
import math
from typing import Sequence
from .indicators import Candle
from .ml_forecaster import ChronologicalSoftmaxModel
from .prediction_ledger import PredictionLedger

class ForecastTrackingError(ValueError):
    pass

def record_latest_forecast(ledger: PredictionLedger, model: ChronologicalSoftmaxModel,
                           candles: Sequence[Candle], *, interval_ms: int,
                           symbol: str = "BTCIRT", model_version: str | None = None) -> int:
    """Persist a forecast for the latest closed candle; duplicates are errors."""
    data = tuple(candles)
    if interval_ms <= 0 or len(data) < 21:
        raise ForecastTrackingError("positive interval and at least 21 candles are required")
    if any(b.timestamp_ms-a.timestamp_ms != interval_ms for a,b in zip(data,data[1:])):
        raise ForecastTrackingError("forecast input must be contiguous")
    if data[-1].timestamp_ms % interval_ms:
        raise ForecastTrackingError("latest candle timestamp is not interval-aligned")
    forecast = model.predict(data)
    features = model.features(data)
    # Timestamp marks interval start; target close is observable after H+1 intervals.
    maturity_ms = (model.horizon + 1) * interval_ms
    return ledger.record(symbol=symbol, predicted_at_ms=data[-1].timestamp_ms,
        horizon_ms=maturity_ms, probabilities=forecast.probabilities, features=features,
        model_version=model_version or model.VERSION, dataset_sha256=model.dataset_sha256)

def resolve_matured_forecasts(ledger: PredictionLedger, candles: Sequence[Candle], *,
                              interval_ms: int, now_ms: int, edge_bps: float,
                              symbol: str = "BTCIRT", model_version: str | None = None,\n                              limit: int = 1000) -> tuple[int,int]:
    """Resolve only when exact target candle exists and its close time has passed."""
    data = tuple(candles)
    if interval_ms <= 0 or now_ms <= 0 or not math.isfinite(edge_bps) or not 0 < edge_bps <= 500:
        raise ForecastTrackingError("invalid resolver parameters")
    if any(b.timestamp_ms-a.timestamp_ms != interval_ms for a,b in zip(data,data[1:])):
        raise ForecastTrackingError("resolver candles must be contiguous")
    by_start = {c.timestamp_ms:c for c in data}
    resolved = waiting = 0
    threshold = edge_bps / 10000.0
    for pending in ledger.pending_due(now_ms=now_ms, limit=limit,\n                                      model_version=model_version, symbol=symbol):
        if pending.symbol != symbol:
            continue
        target_start = pending.label_due_at_ms - interval_ms
        target = by_start.get(target_start)
        origin = by_start.get(pending.predicted_at_ms)
        if origin is None or target is None or target_start + interval_ms > now_ms:
            waiting += 1
            continue
        realised = math.log(float(target.close / origin.close))
        actual_class = 0 if realised < -threshold else 2 if realised > threshold else 1
        ledger.resolve(pending.prediction_id, actual_class=actual_class,
                       observed_at_ms=target_start + interval_ms)
        resolved += 1
    return resolved, waiting