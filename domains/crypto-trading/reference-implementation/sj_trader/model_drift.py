"""Online model-drift diagnostics; alerts only, never retrains or trades."""
from __future__ import annotations
from dataclasses import dataclass
import math
from collections import deque
from typing import Sequence

@dataclass(frozen=True)
class DriftObservation:
    timestamp_ms: int
    probabilities: tuple[float, float, float]
    actual_class: int
    features: tuple[float, ...] = ()

@dataclass(frozen=True)
class DriftReport:
    observations: int
    accuracy: float
    brier_score: float
    log_loss: float
    baseline_accuracy: float
    accuracy_drop: float
    feature_psi: tuple[float, ...]
    alerts: tuple[str, ...]
    status: str

def _psi(reference: Sequence[float], current: Sequence[float], bins: int = 10) -> float:
    if len(reference) < 20 or len(current) < 20:
        raise ValueError("PSI requires at least 20 reference and current values")
    ordered=sorted(float(x) for x in reference)
    if not all(math.isfinite(x) for x in ordered) or not all(math.isfinite(float(x)) for x in current):
        raise ValueError("feature values must be finite")
    cuts=[ordered[min(len(ordered)-1,int(len(ordered)*i/bins))] for i in range(1,bins)]
    def shares(values):
        counts=[0]*bins
        for value in values:
            idx=0
            while idx < len(cuts) and value > cuts[idx]: idx+=1
            counts[idx]+=1
        total=len(values)
        return [max(c/total,1e-6) for c in counts]
    a,b=shares(reference),shares(current)
    return sum((y-x)*math.log(y/x) for x,y in zip(a,b))

class ModelDriftMonitor:
    """Compare a frozen reference window with a later, fully-labelled window."""
    def __init__(self, *, min_window: int = 100, accuracy_drop_limit: float = 0.08,
                 psi_limit: float = 0.25, brier_limit: float = 0.75):
        if min_window < 20 or not 0 < accuracy_drop_limit < 1 or psi_limit <= 0 or not 0 < brier_limit <= 2:
            raise ValueError("invalid drift-monitor thresholds")
        self.min_window=min_window; self.accuracy_drop_limit=accuracy_drop_limit
        self.psi_limit=psi_limit; self.brier_limit=brier_limit
        self._reference=[]; self._current=[]

    def add_reference(self, observation: DriftObservation) -> None:
        self._validate(observation)
        if self._current: raise ValueError("reference window is frozen after monitoring starts")
        if self._reference and observation.timestamp_ms <= self._reference[-1].timestamp_ms:
            raise ValueError("reference observations must be strictly chronological")
        if self._reference and len(observation.features) != len(self._reference[0].features):
            raise ValueError("reference feature dimensions must be consistent")
        self._reference.append(observation)

    def add_observation(self, observation: DriftObservation) -> DriftReport:
        self._validate(observation)
        if len(self._reference) < self.min_window:
            raise ValueError("reference window is not mature")
        previous=self._current[-1].timestamp_ms if self._current else self._reference[-1].timestamp_ms
        if observation.timestamp_ms <= previous:
            raise ValueError("monitor observations must follow the frozen reference chronologically")
        if len(observation.features) != len(self._reference[0].features):
            raise ValueError("monitor feature dimensions must match reference")
        self._current.append(observation)
        return self.report()

    @staticmethod
    def _validate(o):
        if o.timestamp_ms <= 0 or o.actual_class not in (0,1,2) or len(o.probabilities)!=3:
            raise ValueError("invalid drift observation")
        if any(not math.isfinite(float(p)) or p < 0 or p > 1 for p in o.probabilities):
            raise ValueError("probabilities must be finite and in [0,1]")
        if abs(sum(o.probabilities)-1)>1e-6:
            raise ValueError("probabilities must sum to one")
        if any(not math.isfinite(float(x)) for x in o.features):
            raise ValueError("features must be finite")

    def report(self) -> DriftReport:
        if len(self._current) < self.min_window:
            return DriftReport(len(self._current),0.0,0.0,0.0,0.0,0.0,(),(), "warming_up")
        def metrics(rows):
            acc=sum(max(range(3),key=lambda k:r.probabilities[k])==r.actual_class for r in rows)/len(rows)
            brier=sum(sum((r.probabilities[k]-(1.0 if r.actual_class==k else 0.0))**2 for k in range(3)) for r in rows)/len(rows)
            loss=-sum(math.log(max(r.probabilities[r.actual_class],1e-12)) for r in rows)/len(rows)
            return acc,brier,loss
        ref_acc,_,_=metrics(self._reference[-self.min_window:])
        acc,brier,loss=metrics(self._current[-self.min_window:])
        alerts=[]
        if ref_acc-acc >= self.accuracy_drop_limit: alerts.append("out_of_sample_accuracy_drop")
        if brier >= self.brier_limit: alerts.append("probability_quality_degraded")
        width=min((len(x.features) for x in self._reference[-self.min_window:]+self._current[-self.min_window:]),default=0)
        psi=tuple(_psi([r.features[i] for r in self._reference[-self.min_window:]],
                       [r.features[i] for r in self._current[-self.min_window:]])
                  for i in range(width))
        if any(x >= self.psi_limit for x in psi): alerts.append("feature_distribution_shift")
        return DriftReport(len(self._current),acc,brier,loss,ref_acc,ref_acc-acc,psi,tuple(alerts),
                           "drift_detected" if alerts else "no_drift_detected")