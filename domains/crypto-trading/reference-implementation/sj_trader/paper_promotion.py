"""Fail-closed research promotion gate. It does not execute or enable orders."""
from __future__ import annotations
from dataclasses import dataclass
from .ml_walk_forward import WalkForwardReport
from .model_drift import DriftReport
from .quality_monitor import ModelQualityReport, promotion_quality_blockers

@dataclass(frozen=True)
class PromotionEvidence:
    walk_forward: WalkForwardReport
    drift: DriftReport
    dataset_is_real_nobitex: bool
    manifest_complete: bool
    order_flow_tests_passed: bool
    news_validation_tests_passed: bool
    meta_agent_tests_passed: bool
    ci_run_id: int
    ci_commit_sha: str
    experiment_days: int
    market_regimes_observed: int
    quality_report: ModelQualityReport | None = None

@dataclass(frozen=True)
class PromotionDecision:
    eligible_for_paper_shadow: bool
    blockers: tuple[str, ...]
    evidence_commit: str

class PaperPromotionGate:
    """Require independent OOS, drift, provenance, test and duration evidence."""
    def evaluate(self, evidence: PromotionEvidence) -> PromotionDecision:
        blockers=[]
        wf=evidence.walk_forward; drift=evidence.drift
        if not wf.eligible: blockers.extend("walk_forward:"+x for x in wf.blockers)
        if len(wf.folds)<5: blockers.append("requires_at_least_5_outer_folds")
        if wf.predictions<500: blockers.append("requires_at_least_500_outer_oos_predictions")
        if wf.accuracy<=wf.always_flat_accuracy: blockers.append("must_beat_always_flat_baseline")
        if wf.balanced_accuracy<=1/3: blockers.append("balanced_accuracy_not_above_chance")
        if wf.brier_score>0.60: blockers.append("probability_quality_brier_above_0.60")
        if drift.status!="no_drift_detected": blockers.append("drift_not_clear")
        if evidence.quality_report is None:
            blockers.append("multi_window_quality_report_missing")
        else:
            blockers.extend("quality:" + item for item in promotion_quality_blockers(evidence.quality_report))
        if drift.observations<100: blockers.append("requires_100_or_more_recent_labelled_drift_observations")
        if evidence.dataset_is_real_nobitex is not True: blockers.append("real_nobitex_dataset_not_verified")
        if evidence.manifest_complete is not True: blockers.append("dataset_manifest_or_provenance_incomplete")
        if not evidence.order_flow_tests_passed: blockers.append("order_flow_independent_tests_not_passed")
        if not evidence.news_validation_tests_passed: blockers.append("news_validation_independent_tests_not_passed")
        if not evidence.meta_agent_tests_passed: blockers.append("meta_agent_independent_tests_not_passed")
        if evidence.ci_run_id<=0 or len(evidence.ci_commit_sha)!=40: blockers.append("missing_immutable_ci_evidence")
        if evidence.experiment_days<30: blockers.append("requires_at_least_30_days_of_real_market_observation")
        if evidence.market_regimes_observed<3: blockers.append("requires_at_least_3_distinct_market_regimes")
        return PromotionDecision(not blockers,tuple(blockers),evidence.ci_commit_sha)