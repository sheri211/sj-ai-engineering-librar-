"""Conservative deterministic news-story lineage and explicit revision signals.

This module groups near-identical headlines and detects explicit correction,
retraction, update and polarity-conflict markers. It is not semantic fact
verification and must never be treated as independent source corroboration.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
import re
from urllib.parse import urlparse


_REVISION_PATTERNS = {
    "correction": re.compile(r"\b(correct(?:ion|ed)?|we corrected|erratum)\b", re.I),
    "retraction": re.compile(r"\b(retract(?:ion|ed)?|withdrawn|pulled back)\b", re.I),
    "update": re.compile(r"\b(update|updated|developing|follow[- ]?up)\b", re.I),
    "denial": re.compile(r"\b(den(?:y|ies|ied)|denial|disputes?|refutes?)\b", re.I),
}
_POSITIVE = re.compile(r"\b(approved|approval|inflow|inflows|increase[sd]?|rise[sd]?|surge[sd]?|wins?|accept(?:ed|s)?)\b", re.I)
_NEGATIVE = re.compile(r"\b(rejected|rejection|outflow|outflows|decrease[sd]?|fall[en]?|crash(?:ed)?|decline[sd]?|denied|loses?|lost)\b", re.I)
_STOP = {"the","a","an","and","or","to","of","in","on","for","with","from","by","as","at","is","are","was","were","be","after","before","says","said","bitcoin","btc","crypto","market","report","reports","news","update","updated","correction","corrected","retraction","retracted","denial","denies","denied"}


@dataclass(frozen=True)
class StoryLineage:
    story_id: str
    observation_count: int
    source_ids: tuple[str, ...]
    urls: tuple[str, ...]
    revision_types: tuple[str, ...]
    polarity_conflict: bool
    conflict_note: str | None


def _timestamp(value: str) -> datetime:
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        raise ValueError("story publication timestamp must include timezone")
    return parsed


def _tokens(item) -> set[str]:
    text = (item.title + " " + item.text).casefold()
    return {token for token in re.findall(r"[a-z0-9]{3,}", text)
            if token not in _STOP and not token.isdigit()}


def _revision(item) -> set[str]:
    text = item.title + " " + item.text[:1500]
    return {name for name, pattern in _REVISION_PATTERNS.items()
            if pattern.search(text)}


def _polarity(item) -> int:
    text = item.title + " " + item.text[:1500]
    positive = len(_POSITIVE.findall(text))
    negative = len(_NEGATIVE.findall(text))
    return 1 if positive > negative else -1 if negative > positive else 0


def build_story_lineages(items, *, max_age_hours: int = 72) -> tuple[StoryLineage, ...]:
    """Group only strong lexical matches; never infer semantic truth or source independence."""
    if not 1 <= max_age_hours <= 168:
        raise ValueError("max_age_hours must be between 1 and 168")
    observations = []
    for item in items:
        parsed = urlparse(item.url)
        if parsed.scheme != "https" or not parsed.hostname:
            continue
        tokens = _tokens(item)
        if len(tokens) < 2:
            continue
        observations.append((item, tokens, _revision(item), _polarity(item),
                             _timestamp(item.published_at), item.url.split("#", 1)[0]))
    observations.sort(key=lambda row: row[4])
    groups = []
    for obs in observations:
        item, tokens, _, _, published, canonical = obs
        best = None
        best_score = 0.0
        for group in groups:
            anchor = group[0]
            delta = abs((published - anchor[4]).total_seconds())
            if delta > max_age_hours * 3600:
                continue
            same_url = canonical == anchor[5]
            union = tokens | anchor[1]
            score = len(tokens & anchor[1]) / len(union) if union else 0.0
            if same_url or score >= 0.50:
                candidate = 1.0 if same_url else score
                if candidate > best_score:
                    best, best_score = group, candidate
        if best is None:
            groups.append([obs])
        else:
            best.append(obs)

    result = []
    for group in groups:
        revisions = sorted({kind for row in group for kind in row[2]})
        # Keep standalone correction/retraction/update/denial notices visible;
        # otherwise a one-item correction could bypass the governed evidence gate.
        if len(group) < 2 and not revisions:
            continue
        signs = {row[3] for row in group if row[3] != 0}
        conflict = len(signs) > 1
        urls = tuple(sorted({row[5] for row in group}))
        sources = tuple(sorted({row[0].source_id for row in group}))
        # Stable identifier is based on the earliest canonical URL, not arrival order.
        import hashlib
        story_id = hashlib.sha256((urls[0] + "|" + group[0][4].date().isoformat()).encode()).hexdigest()[:20]
        result.append(StoryLineage(
            story_id=story_id,
            observation_count=len(group),
            source_ids=sources,
            urls=urls,
            revision_types=tuple(revisions),
            polarity_conflict=conflict,
            conflict_note=("Opposing explicit headline/body polarity markers detected; manual verification required."
                           if conflict else None),
        ))
    return tuple(sorted(result, key=lambda x: x.story_id))
