"""Rebuild model-drift diagnostics from the durable, delayed-label forecast ledger."""
from __future__ import annotations
from dataclasses import dataclass
from .model_drift import ModelDriftMonitor, DriftReport
from .prediction_ledger import PredictionLedger
from .regimes import RegimePoint
from typing import Mapping

def evaluate_persisted_drift(ledger: PredictionLedger, *, model_version: str,
                            baseline_size: int=100, current_size: int=100) -> DriftReport:
    if not model_version or baseline_size<20 or current_size<20:
        raise ValueError("model version and windows of at least 20 are required")
    rows=ledger.labelled_observations(model_version=model_version,limit=baseline_size+current_size)
    if len(rows)<baseline_size:
        raise ValueError("insufficient labelled forecasts to build a frozen reference window")
    monitor=ModelDriftMonitor(min_window=baseline_size)
    reference=rows[:baseline_size]
    current=rows[baseline_size:baseline_size+current_size]
    for row in reference: monitor.add_reference(row)
    if len(current)<current_size:
        return monitor.report()
    report=None
    for row in current: report=monitor.add_observation(row)
    return report if report is not None else monitor.report()

@dataclass(frozen=True)
class RegimeDriftSlice:
    regime: str
    labelled_samples: int
    baseline_samples: int
    current_samples: int
    status: str
    report: DriftReport | None


@dataclass(frozen=True)
class PersistedRegimeDriftReport:
    model_version: str
    symbol: str
    total_labelled: int
    slices: tuple[RegimeDriftSlice, ...]


def evaluate_persisted_regime_drift(
    ledger: PredictionLedger, *, model_version: str,
    regime_by_timestamp: Mapping[int, RegimePoint], symbol: str = "BTCIRT",
    baseline_size: int = 100, current_size: int = 100,
) -> PersistedRegimeDriftReport:
    """Evaluate drift per causal regime using only matured, timestamp-matched labels.

    Missing regime annotations are excluded, never interpolated. Each regime
    has independent chronological baseline/current windows. Incomplete windows
    are explicitly warming_up, not reported as healthy.
    """
    if not model_version or not symbol or baseline_size < 20 or current_size < 20:
        raise ValueError("model version, symbol and windows of at least 20 are required")
    if any(key != point.timestamp_ms for key, point in regime_by_timestamp.items()):
        raise ValueError("regime map keys must equal RegimePoint timestamps")
    rows = ledger.labelled_observations(model_version=model_version, symbol=symbol, limit=100000)
    grouped: dict[str, list] = {}
    for row in rows:
        point = regime_by_timestamp.get(row.timestamp_ms)
        if point is not None:
            grouped.setdefault(point.regime.value, []).append(row)
    slices = []
    for name in sorted(grouped):
        observations = grouped[name]
        baseline = observations[:baseline_size]
        current = observations[baseline_size:baseline_size + current_size]
        if len(baseline) < baseline_size:
            slices.append(RegimeDriftSlice(name, len(observations), len(baseline),
                                           len(current), "warming_up", None))
            continue
        monitor = ModelDriftMonitor(min_window=baseline_size)
        for observation in baseline:
            monitor.add_reference(observation)
        report = monitor.report()
        for observation in current:
            report = monitor.add_observation(observation)
        status = report.status if len(current) >= current_size else "warming_up"
        slices.append(RegimeDriftSlice(name, len(observations), len(baseline),
                                       len(current), status, report))
    return PersistedRegimeDriftReport(model_version, symbol, len(rows), tuple(slices))
