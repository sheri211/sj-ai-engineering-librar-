"""Rebuild model-drift diagnostics from the durable, delayed-label forecast ledger."""
from __future__ import annotations
from .model_drift import ModelDriftMonitor, DriftReport
from .prediction_ledger import PredictionLedger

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
    if len(current)<baseline_size:
        return monitor.report()
    report=None
    for row in current: report=monitor.add_observation(row)
    return report if report is not None else monitor.report()