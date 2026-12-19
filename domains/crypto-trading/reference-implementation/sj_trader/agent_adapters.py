"""Typed adapters from specialist research reports into the Meta-Agent evidence contract."""
from __future__ import annotations
from dataclasses import replace
from decimal import Decimal
from .meta_agent import AgentEvidence
from .ml_forecaster import Forecast
from .news_agent import NewsReport
from .news_pipeline import NewsPipelineReport
from .order_flow_agent import OrderFlowReport

def _unit(value: Decimal | float | str) -> Decimal:
    result=Decimal(str(value))
    if not result.is_finite() or not 0<=result<=1: raise ValueError("score and reliability must be in [0,1]")
    return result

def order_flow_evidence(report: OrderFlowReport, *, reliability: Decimal | str) -> AgentEvidence:
    rel=_unit(reliability)
    if report.signal=="BUY_PRESSURE": direction="bullish"
    elif report.signal=="SELL_PRESSURE": direction="bearish"
    else: direction="neutral"
    score=min(Decimal(1),(abs(report.volume_imbalance)+abs(report.depth_imbalance))/2)
    conflict=any("conflicts" in reason for reason in report.reasons)
    return AgentEvidence("order_flow",direction,score,rel,report.observed_at_ms,report.trade_count,
        "conflicted" if conflict else "ok")

def news_evidence(report: NewsReport, *, reliability: Decimal | str) -> AgentEvidence:
    rel=_unit(reliability)
    count=len(report.accepted)
    if count:
        latest=max(item.published_at_ms for item in report.accepted)
        source_quality=sum((Decimal(str(item.credibility_weight)) for item in report.accepted),Decimal(0))/count
    else:
        latest=0; source_quality=Decimal(0)
    score=min(Decimal(1),abs(Decimal(str(report.aggregate_sentiment))))
    direction="bullish" if report.aggregate_sentiment>0 else "bearish" if report.aggregate_sentiment<0 else "neutral"
    effective_reliability=rel*source_quality
    status="ok" if report.status=="validated_news_available" and count>=2 else "insufficient_news"
    return AgentEvidence("news",direction,score,effective_reliability,latest,count,status)

def unverified_news_evidence(report: NewsReport, *, reliability: Decimal | str) -> AgentEvidence:
    """Adapt raw news only as explicitly unverified, never as trusted council evidence."""
    evidence = news_evidence(report, reliability=reliability)
    return replace(evidence, reliability=Decimal(0), status="unverified_sources")


def news_pipeline_evidence(report: NewsPipelineReport, *, reliability: Decimal | str) -> AgentEvidence:
    """Fail closed when persistent lineage flags corrections or contradictory claims."""
    if not isinstance(report, NewsPipelineReport):
        raise TypeError("news pipeline evidence requires a NewsPipelineReport")
    evidence = news_evidence(report.analysis, reliability=reliability)
    blocked = any(
        item.polarity_conflict
        or bool(set(item.revision_types) & {"correction", "retraction", "denial"})
        for item in report.story_lineages
    )
    if blocked:
        return replace(evidence, reliability=Decimal(0), status="conflicted")
    source_reports = [assessment for _, assessment in report.story_source_assessments]
    # The pipeline path is stricter than the legacy raw-report adapter:
    # domain diversity alone is not proof of independent ownership/editorial origin.
    if not source_reports or not any(
        assessment.status == "independently_corroborated"
        and assessment.corroboration_count >= 2
        for assessment in source_reports
    ):
        return replace(evidence, reliability=Decimal(0), status="unverified_sources")
    return evidence


def ml_evidence(forecast: Forecast, *, observed_at_ms: int, reliability: Decimal | str) -> AgentEvidence:
    rel=_unit(reliability)
    down,flat,up=(Decimal(str(x)) for x in forecast.probabilities)
    if forecast.label=="up": direction="bullish"; score=up
    elif forecast.label=="down": direction="bearish"; score=down
    else: direction="neutral"; score=Decimal(0)
    return AgentEvidence("ml",direction,score,rel,observed_at_ms,forecast.trained_samples,
        "ok" if forecast.label in ("up","down","flat") else "uncertain")