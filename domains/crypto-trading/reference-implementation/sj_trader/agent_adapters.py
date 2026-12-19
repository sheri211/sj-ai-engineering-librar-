"""Typed adapters from specialist research reports into the Meta-Agent evidence contract."""
from __future__ import annotations
from dataclasses import replace
import hashlib
from decimal import Decimal
from .meta_agent import AgentEvidence
from .ml_forecaster import Forecast
from .news_agent import NewsReport
from .news_pipeline import NewsPipelineReport
from .order_flow_agent import OrderFlowReport
from .price_action_context import MultiTimeframePriceActionReport

def _unit(value: Decimal | float | str) -> Decimal:
    result=Decimal(str(value))
    if not result.is_finite() or not 0<=result<=1: raise ValueError("score and reliability must be in [0,1]")
    return result

def order_flow_evidence(report: OrderFlowReport, *, reliability: Decimal | str,
                        independence_group: str = "", evidence_fingerprint: str = "") -> AgentEvidence:
    rel=_unit(reliability)
    if not getattr(report, "trade_side_semantics_verified", False):
        return AgentEvidence("order_flow", "neutral", Decimal(0), Decimal(0),
            report.observed_at_ms, report.trade_count, "unverified_trade_side_semantics")
    if report.signal=="BUY_PRESSURE": direction="bullish"
    elif report.signal=="SELL_PRESSURE": direction="bearish"
    else: direction="neutral"
    score=min(Decimal(1),(abs(report.volume_imbalance)+abs(report.depth_imbalance))/2)
    conflict=any("conflicts" in reason for reason in report.reasons)
    return AgentEvidence("order_flow",direction,score,rel,report.observed_at_ms,report.trade_count,
        "conflicted" if conflict else "ok", bool(independence_group and evidence_fingerprint),
        independence_group, evidence_fingerprint)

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
    # Only sentiment items belonging to a lineage with verified independent
    # corroboration may influence the news vote. A separate verified story must
    # never "launder" unrelated or unverified headlines into the aggregate.
    assessment_by_story = dict(report.story_source_assessments)
    eligible_urls = set()
    independent_groups = set()
    for lineage in report.story_lineages:
        assessment = assessment_by_story.get(lineage.story_id)
        if (assessment is not None
                and assessment.status == "independently_corroborated"
                and assessment.corroboration_count >= 2):
            eligible_urls.update(lineage.urls)
            independent_groups.update(assessment.verified_independent_groups)
    accepted = tuple(item for item in report.analysis.accepted
                     if item.canonical_url in eligible_urls)
    if len(accepted) < 2:
        return replace(evidence, reliability=Decimal(0), status="unverified_sources")
    total_weight = sum((Decimal(str(item.credibility_weight)) for item in accepted), Decimal(0))
    if total_weight <= 0:
        return replace(evidence, reliability=Decimal(0), status="unverified_sources")
    aggregate = sum((Decimal(str(item.sentiment_score)) * Decimal(str(item.credibility_weight))
                     for item in accepted), Decimal(0)) / total_weight
    filtered_report = replace(report.analysis, accepted=accepted,
                               aggregate_sentiment=float(aggregate),
                               status="validated_news_available")
    result = news_evidence(filtered_report, reliability=reliability)
    if len(independent_groups) < 2:
        return replace(result, reliability=Decimal(0), status="unverified_sources")
    group = "verified_news"
    fingerprint_material = "|".join(sorted(item.canonical_url for item in accepted))
    fingerprint = hashlib.sha256(fingerprint_material.encode("utf-8")).hexdigest()
    return replace(result, provenance_verified=True, independence_group=group,
                   evidence_fingerprint=fingerprint)


def ml_evidence(forecast: Forecast, *, observed_at_ms: int, reliability: Decimal | str,
                independence_group: str = "", evidence_fingerprint: str = "") -> AgentEvidence:
    rel=_unit(reliability)
    down,flat,up=(Decimal(str(x)) for x in forecast.probabilities)
    if forecast.label=="up": direction="bullish"; score=up
    elif forecast.label=="down": direction="bearish"; score=down
    else: direction="neutral"; score=Decimal(0)
    return AgentEvidence("ml",direction,score,rel,observed_at_ms,forecast.trained_samples,
        "ok" if forecast.label in ("up","down","flat") else "uncertain",
        bool(independence_group and evidence_fingerprint), independence_group, evidence_fingerprint)

def price_action_evidence(report: MultiTimeframePriceActionReport) -> AgentEvidence:
    """Expose OHLCV price-action context as explicitly non-independent evidence.

    Candle patterns and market structure share the same underlying Nobitex
    OHLCV feed as technical indicators. Reliability is deliberately zero and
    status is non-votable until a separately validated evidence design exists.
    """
    if not isinstance(report, MultiTimeframePriceActionReport):
        raise TypeError("price-action evidence requires a MultiTimeframePriceActionReport")
    direction = report.structural_alignment if report.structural_alignment in {"bullish", "bearish"} else "neutral"
    observed = max((item.latest_available_time_ms for item in report.timeframes), default=0)
    count = sum(item.completed_candle_count for item in report.timeframes)
    material = [str(report.as_of_time_ms), report.structural_alignment]
    for item in sorted(report.timeframes, key=lambda x: (x.interval_ms, x.name)):
        material.extend((item.name, str(item.interval_ms), str(item.completed_candle_count),
                         item.structure.bias.value,
                         ",".join(event.event_type.value for event in item.structure.events),
                         ",".join(match.pattern for match in item.patterns)))
    fingerprint = hashlib.sha256("|".join(material).encode("utf-8")).hexdigest()
    return AgentEvidence(
        "price_action", direction, Decimal(0), Decimal(0), observed, count,
        "correlated_ohlcv_features", False, "nobitex_btcirt_ohlcv", fingerprint,
    )
