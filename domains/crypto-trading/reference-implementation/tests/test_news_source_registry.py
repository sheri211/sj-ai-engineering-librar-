from dataclasses import replace

from sj_trader.news_agent import NewsItem
from sj_trader.news_source_registry import (
    DEFAULT_SOURCE_REGISTRY, NewsSourceRegistry,
)


def item(source, host):
    return NewsItem(
        url=f"https://{host}/story",
        title="Bitcoin exchange announces new market rule",
        published_at="2026-12-19T10:00:00+00:00",
        fetched_at="2026-12-19T10:01:00+00:00",
        source_id=source,
        text="The exchange announced a new market rule.",
    )


def test_default_registry_never_assumes_domain_diversity_is_independence():
    registry = NewsSourceRegistry()
    report = registry.assess_story([
        item("coindesk", "www.coindesk.com"),
        item("cointelegraph", "cointelegraph.com"),
        item("decrypt", "decrypt.co"),
    ])
    assert report.distinct_publisher_groups == 3
    assert report.corroboration_count == 0
    assert report.status == "unverified"


def test_http_and_userinfo_urls_are_rejected():
    registry = NewsSourceRegistry()
    assert not registry.assess("coindesk", "http://www.coindesk.com/story").host_matches_registry
    assert not registry.assess("coindesk", "https://user@www.coindesk.com/story").host_matches_registry
    assert not registry.assess("coindesk", "https://www.coindesk.com:8443/story").host_matches_registry


def test_ownership_without_editorial_independence_is_not_a_verified_vote():
    profile = replace(DEFAULT_SOURCE_REGISTRY[0], ownership_verified=True, confidence=0.9)
    registry = NewsSourceRegistry((profile,))
    result = registry.assess(profile.source_id, "https://www.coindesk.com/story")
    assert result.provenance_verified is False
    assert result.eligible_independent_vote is False
    assert result.confidence == 0


def test_unknown_source_and_host_mismatch_receive_zero_trust():
    registry = NewsSourceRegistry()
    unknown = registry.assess("unknown_feed", "https://unknown.example/story")
    mismatch = registry.assess("coindesk", "https://attacker.example/story")
    assert unknown.confidence == 0
    assert not unknown.eligible_independent_vote
    assert mismatch.confidence == 0
    assert not mismatch.host_matches_registry


def test_verified_profiles_count_wire_parent_once():
    profiles = tuple(
        replace(p, ownership_verified=True, editorial_independence_verified=True, confidence=0.8,
                wire_parent="shared-wire", wire_relationship_verified=True)
        if p.source_id in {"coindesk", "cointelegraph"}
        else replace(p, ownership_verified=True, editorial_independence_verified=True, confidence=0.7)
        for p in DEFAULT_SOURCE_REGISTRY
    )
    registry = NewsSourceRegistry(profiles)
    report = registry.assess_story([
        item("coindesk", "www.coindesk.com"),
        item("cointelegraph", "cointelegraph.com"),
        item("decrypt", "decrypt.co"),
    ])
    assert report.corroboration_count == 2
    assert report.status == "independently_corroborated"
    assert report.verified_independent_groups == ("decrypt", "shared-wire")


def test_same_publisher_group_cannot_vote_twice():
    profiles = tuple(replace(p, ownership_verified=True, editorial_independence_verified=True, confidence=0.8,
                             wire_parent="same-group", wire_relationship_verified=True)
                    for p in DEFAULT_SOURCE_REGISTRY
                    if p.source_id in {"coindesk", "cointelegraph"})
    registry = NewsSourceRegistry(profiles)
    report = registry.assess_story([
        item("coindesk", "www.coindesk.com"),
        item("cointelegraph", "cointelegraph.com"),
    ])
    assert report.corroboration_count == 1
    assert report.status == "single_verified_group"
