"""Fail-closed model quality alerts and chronological window comparisons."""
from __future__ import annotations
from dataclasses import dataclass
import math
from .model_drift import DriftObservation
from .prediction_ledger import PredictionLedger
from .drift_service import (evaluate_persisted_drift, evaluate_persisted_regime_drift,
                           PersistedRegimeDriftReport)

@dataclass(frozen=True)
class WindowMetrics:
    label: str
    samples: int
    start_ms: int | None
    end_ms: int | None
    accuracy: float | None
    balanced_accuracy: float | None
    brier_score: float | None
    log_loss: float | None

@dataclass(frozen=True)
class QualityAlert:
    severity: str
    code: str
    message: str
    observed: float | None
    threshold: float | None

@dataclass(frozen=True)
class ModelQualityReport:
    model_version: str
    symbol: str
    windows: tuple[WindowMetrics,...]
    alerts: tuple[QualityAlert,...]
    overall_drift_status: str
    regime_drift: PersistedRegimeDriftReport
    promotion_blocked: bool

def _metrics(label: str, rows: tuple[DriftObservation,...]) -> WindowMetrics:
    if not rows:
        return WindowMetrics(label,0,None,None,None,None,None,None)
    correct=[int(max(range(3),key=lambda k:r.probabilities[k])==r.actual_class) for r in rows]
    accuracy=sum(correct)/len(rows)
    recalls=[]
    for cls in range(3):
        actual=[i for i,r in enumerate(rows) if r.actual_class==cls]
        if actual: recalls.append(sum(correct[i] for i in actual)/len(actual))
    balanced=sum(recalls)/len(recalls) if len(recalls)==3 else None
    brier=sum(sum((r.probabilities[k]-(1.0 if r.actual_class==k else 0.0))**2 for k in range(3)) for r in rows)/len(rows)
    logloss=-sum(math.log(max(r.probabilities[r.actual_class],1e-12)) for r in rows)/len(rows)
    return WindowMetrics(label,len(rows),rows[0].timestamp_ms,rows[-1].timestamp_ms,
                         accuracy,balanced,brier,logloss)

def compare_model_windows(ledger: PredictionLedger, *, model_version: str,
                          symbol: str="BTCIRT", window_size: int=100,
                          windows: int=3) -> tuple[WindowMetrics,...]:
    """Return equal-sized chronological, fully-labelled, non-overlapping windows."""
    if not model_version or not symbol or not 20 <= window_size <= 10000 or not 2 <= windows <= 12:
        raise ValueError("invalid model identity or comparison window bounds")
    rows=ledger.labelled_observations(model_version=model_version,symbol=symbol,
                                      limit=100000)
    rows=rows[-window_size*windows:]
    if len(rows)<window_size*windows:
        return tuple(_metrics(f"window_{i+1}",tuple(rows[i*window_size:(i+1)*window_size]))
                     for i in range(windows))
    return tuple(_metrics(f"window_{i+1}",tuple(rows[i*window_size:(i+1)*window_size]))
                 for i in range(windows))

def evaluate_model_quality(ledger: PredictionLedger, *, model_version: str,
                           symbol: str="BTCIRT", window_size: int=100,
                           windows: int=3, accuracy_drop_limit: float=0.08,
                           brier_increase_limit: float=0.05,
                           logloss_increase_limit: float=0.10) -> ModelQualityReport:
    if not 0 < accuracy_drop_limit < 1 or not 0 < brier_increase_limit < 2 or not 0 < logloss_increase_limit < 20:
        raise ValueError("invalid quality alert thresholds")
    compared=compare_model_windows(ledger,model_version=model_version,symbol=symbol,
                                   window_size=window_size,windows=windows)
    alerts=[]
    first,last=compared[0],compared[-1]
    if first.samples<window_size or last.samples<window_size:
        alerts.append(QualityAlert("warning","insufficient_matured_evidence",
            "برای مقایسه معتبر، تعداد کافی پیش‌بینی بالغ و برچسب‌خورده لازم است.",None,float(window_size)))
    elif first.accuracy is not None and last.accuracy is not None:
        drop=first.accuracy-last.accuracy
        if drop>=accuracy_drop_limit:
            alerts.append(QualityAlert("critical","accuracy_degradation",
                "دقت در آخرین پنجره نسبت به پنجره مرجع افت کرده است.",drop,accuracy_drop_limit))
        if last.brier_score is not None and first.brier_score is not None:
            delta=last.brier_score-first.brier_score
            if delta>=brier_increase_limit:
                alerts.append(QualityAlert("critical","brier_degradation",
                    "خطای احتمالاتی Brier افزایش معنادار دارد.",delta,brier_increase_limit))
        if last.log_loss is not None and first.log_loss is not None:
            delta=last.log_loss-first.log_loss
            if delta>=logloss_increase_limit:
                alerts.append(QualityAlert("critical","logloss_degradation",
                    "Log-loss در پنجره اخیر بدتر شده است.",delta,logloss_increase_limit))
    overall=evaluate_persisted_drift(ledger,model_version=model_version,
        baseline_size=window_size,current_size=window_size,symbol=symbol) if sum(
        x.samples for x in compared)>=2*window_size else None
    regime=evaluate_persisted_regime_drift(ledger,model_version=model_version,symbol=symbol,
        baseline_size=window_size,current_size=window_size)
    if overall is None:
        overall_status="warming_up"
    else:
        overall_status=overall.status
        if overall.status=="drift_detected":
            alerts.append(QualityAlert("critical","overall_model_drift",
                "پایش کلی افت یا تغییر توزیع مدل را تشخیص داده است.",None,None))
    for item in regime.slices:
        if item.status=="drift_detected":
            alerts.append(QualityAlert("critical","regime_drift:"+item.regime,
                "افت کیفیت در رژیم بازار "+item.regime+" تشخیص داده شد.",None,None))
    covered_regimes={item.regime for item in regime.slices
                     if item.regime in {"trend_up","trend_down","range","high_volatility"}}
    if len(covered_regimes)<3:
        alerts.append(QualityAlert("warning","insufficient_regime_coverage",
            "برای ارزیابی ارتقا، حداقل سه رژیم شناخته‌شده با پنجره‌های بالغ لازم است.",
            float(len(covered_regimes)),3.0))
    incomplete_regimes=any(item.status!="no_drift_detected" for item in regime.slices)
    blocked=(any(a.severity=="critical" or a.code in {
                "insufficient_matured_evidence","insufficient_regime_coverage"}
                for a in alerts)
             or overall_status!="no_drift_detected"
             or len(covered_regimes)<3
             or incomplete_regimes)
    return ModelQualityReport(model_version,symbol,compared,tuple(alerts),overall_status,regime,blocked)

def promotion_quality_blockers(report: ModelQualityReport) -> tuple[str,...]:
    """Fail closed: no promotion if evidence is immature or any quality alarm exists."""
    blockers=[]
    if report.promotion_blocked: blockers.append("model_quality_guard_blocked")
    if len(report.windows)<2 or any(w.samples==0 for w in report.windows):
        blockers.append("insufficient_comparative_window_evidence")
    if report.overall_drift_status!="no_drift_detected":
        blockers.append("overall_drift_not_clear")
    covered={item.regime for item in report.regime_drift.slices
             if item.regime in {"trend_up","trend_down","range","high_volatility"}}
    if len(covered)<3:
        blockers.append("insufficient_matured_regime_coverage")
    if any(item.status!="no_drift_detected" for item in report.regime_drift.slices):
        blockers.append("one_or_more_regime_drift_windows_not_clear")
    return tuple(dict.fromkeys(blockers))
