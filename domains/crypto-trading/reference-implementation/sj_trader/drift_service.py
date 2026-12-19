"""Rebuild overall and per-regime drift diagnostics from durable delayed labels."""
from __future__ import annotations
from dataclasses import dataclass
from typing import Mapping
from .model_drift import ModelDriftMonitor, DriftReport
from .prediction_ledger import PredictionLedger
from .regimes import RegimePoint

def evaluate_persisted_drift(ledger: PredictionLedger, *, model_version: str,
                            baseline_size: int=100, current_size: int=100,
                            symbol: str | None=None) -> DriftReport:
    if not model_version or baseline_size<20 or current_size<20:
        raise ValueError("model version and windows of at least 20 are required")
    rows=ledger.labelled_observations(model_version=model_version,limit=100000,
                                      symbol=symbol)
    if len(rows)<baseline_size:
        raise ValueError("insufficient labelled forecasts to build a frozen reference window")
    monitor=ModelDriftMonitor(min_window=baseline_size)
    for row in rows[:baseline_size]: monitor.add_reference(row)
    if len(rows)<baseline_size+current_size: return monitor.report()
    current=rows[-current_size:]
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
    annotated_labelled: int
    slices: tuple[RegimeDriftSlice,...]

def evaluate_persisted_regime_drift(
    ledger: PredictionLedger, *, model_version: str,
    regime_by_timestamp: Mapping[int,RegimePoint] | None=None,
    symbol: str="BTCIRT", baseline_size: int=100, current_size: int=100,
) -> PersistedRegimeDriftReport:
    """Use regime metadata stored with each forecast; mapping is legacy-only fallback.

    Only matured labels are evaluated. Legacy rows with NULL regime remain
    unclassified. No nearest-neighbour mapping, interpolation, or future data.
    """
    if not model_version or not symbol or baseline_size<20 or current_size<20:
        raise ValueError("model version, symbol and windows of at least 20 are required")
    if regime_by_timestamp is not None and any(k!=v.timestamp_ms for k,v in regime_by_timestamp.items()):
        raise ValueError("regime map keys must equal RegimePoint timestamps")
    all_rows=ledger.labelled_observations(model_version=model_version,symbol=symbol,limit=100000)
    if regime_by_timestamp is None:
        stored=ledger.labelled_regime_observations(model_version=model_version,symbol=symbol,limit=100000)
        grouped={}
        for row in stored: grouped.setdefault(row.regime,[]).append(row.observation)
        annotated=len(stored)
    else:
        grouped={}
        for row in all_rows:
            point=regime_by_timestamp.get(row.timestamp_ms)
            if point is not None: grouped.setdefault(point.regime.value,[]).append(row)
        annotated=sum(len(v) for v in grouped.values())
    slices=[]
    for name in sorted(grouped):
        observations=grouped[name]
        baseline=observations[:baseline_size]
        current=(observations[-current_size:] if len(observations)>=baseline_size+current_size
                 else observations[baseline_size:])
        if len(baseline)<baseline_size:
            slices.append(RegimeDriftSlice(name,len(observations),len(baseline),len(current),"warming_up",None))
            continue
        monitor=ModelDriftMonitor(min_window=baseline_size)
        for observation in baseline: monitor.add_reference(observation)
        report=monitor.report()
        for observation in current: report=monitor.add_observation(observation)
        status=report.status if len(observations)>=baseline_size+current_size else "warming_up"
        slices.append(RegimeDriftSlice(name,len(observations),len(baseline),len(current),status,report))
    return PersistedRegimeDriftReport(model_version,symbol,len(all_rows),annotated,tuple(slices))
