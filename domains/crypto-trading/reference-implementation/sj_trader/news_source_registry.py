"""Explicit publisher provenance registry and conservative story corroboration.

Unknown publishers are never assigned positive trust. Distinct domains are not
assumed to be independent: ownership and wire-service relationships must be
verified before a source can count as independent corroboration.
"""
from __future__ import annotations

from dataclasses import dataclass
from urllib.parse import urlparse


@dataclass(frozen=True)
class NewsSourceProfile:
    source_id: str
    canonical_host: str
    publisher_group: str
    ownership_verified: bool = False
    editorial_independence_verified: bool = False
    wire_parent: str | None = None
    wire_relationship_verified: bool = False
    confidence: float = 0.0
    language: str = "en"
    category: str = "crypto"
    provenance_note: str = ""


# These entries identify configured publishers only. Ownership, editorial
# independence and wire relationships are deliberately unverified by default.
DEFAULT_SOURCE_REGISTRY = (
    NewsSourceProfile("coindesk", "www.coindesk.com", "coindesk"),
    NewsSourceProfile("cointelegraph", "cointelegraph.com", "cointelegraph"),
    NewsSourceProfile("decrypt", "decrypt.co", "decrypt"),
    NewsSourceProfile("bitcoin_magazine", "bitcoinmagazine.com", "bitcoin_magazine"),
    NewsSourceProfile("bitcoin_core", "bitcoincore.org", "bitcoin_core",
                      category="protocol", provenance_note="Project feed; not a general news publisher."),
)


@dataclass(frozen=True)
class SourceAssessment:
    source_id: str
    publisher_group: str
    known_source: bool
    host_matches_registry: bool
    provenance_verified: bool
    confidence: float
    eligible_independent_vote: bool
    reason: str


@dataclass(frozen=True)
class StorySourceAssessment:
    source_count: int
    known_source_count: int
    distinct_publisher_groups: int
    verified_independent_groups: tuple[str, ...]
    corroboration_count: int
    assessments: tuple[SourceAssessment, ...]
    status: str
    reason: str


class NewsSourceRegistry:
    def __init__(self, profiles=DEFAULT_SOURCE_REGISTRY):
        profiles = tuple(profiles)
        ids = [p.source_id for p in profiles]
        hosts = [p.canonical_host.lower() for p in profiles]
        if len(ids) != len(set(ids)) or len(hosts) != len(set(hosts)):
            raise ValueError("source IDs and canonical hosts must be unique")
        for p in profiles:
            if not p.source_id or not p.publisher_group or not 0 <= p.confidence <= 1:
                raise ValueError("invalid source registry profile")
            if "/" in p.canonical_host or "://" in p.canonical_host:
                raise ValueError("canonical_host must be a hostname")
            if p.wire_parent and not p.wire_relationship_verified:
                # A claimed but unverified parent must not be used for grouping.
                continue
        self._by_id = {p.source_id: p for p in profiles}

    def assess(self, source_id: str, url: str) -> SourceAssessment:
        profile = self._by_id.get(source_id)
        try:
            parsed = urlparse(url)
            host = (parsed.hostname or "").lower()
            secure_url = (parsed.scheme.lower() == "https" and bool(host)
                          and parsed.username is None and parsed.password is None
                          and parsed.port in (None, 443))
        except ValueError:
            host = ""
            secure_url = False
        if profile is None:
            return SourceAssessment(source_id, "unknown:" + (source_id or "empty"),
                False, False, False, 0.0, False, "Unknown source; zero trust by default.")
        host_matches = secure_url and host == profile.canonical_host.lower()
        if not host_matches:
            return SourceAssessment(source_id, profile.publisher_group, True,
                False, False, 0.0, False, "Feed host does not match registered canonical host.")
        provenance_verified = (
            profile.ownership_verified
            and profile.editorial_independence_verified
            and (profile.wire_parent is None or profile.wire_relationship_verified)
        )
        eligible = provenance_verified and profile.confidence > 0
        reason = ("Ownership, editorial independence and wire relationships are verified." if eligible else
                  "Ownership, editorial independence, or wire relationships are not fully verified.")
        return SourceAssessment(source_id, profile.publisher_group, True,
            True, provenance_verified, profile.confidence if provenance_verified else 0.0,
            eligible, reason)

    def assess_story(self, observations) -> StorySourceAssessment:
        """Count at most one eligible vote per verified publisher/wire group."""
        assessments = []
        groups = set()
        for item in observations:
            assessment = self.assess(item.source_id, item.url)
            assessments.append(assessment)
            if assessment.eligible_independent_vote:
                profile = self._by_id[item.source_id]
                group = profile.wire_parent if profile.wire_parent else profile.publisher_group
                groups.add(group)
        unique_sources = {a.source_id for a in assessments}
        known = {a.source_id for a in assessments if a.known_source and a.host_matches_registry}
        all_groups = {a.publisher_group for a in assessments if a.known_source and a.host_matches_registry}
        if len(groups) >= 2:
            status = "independently_corroborated"
            reason = "At least two provenance-verified publisher/wire groups support the story."
        elif len(groups) == 1:
            status = "single_verified_group"
            reason = "Only one verified independent publisher/wire group is represented."
        else:
            status = "unverified"
            reason = "No source has verified ownership and wire-relationship provenance; no independent corroboration is claimed."
        return StorySourceAssessment(len(unique_sources), len(known), len(all_groups),
            tuple(sorted(groups)), len(groups), tuple(assessments), status, reason)
