"""Timestamp- and provenance-gated news sentiment input. No web scraping or trade route."""
from __future__ import annotations
from dataclasses import dataclass
from datetime import datetime, timezone
from hashlib import sha256
from urllib.parse import urlparse
import re

@dataclass(frozen=True)
class NewsItem:
    url: str
    title: str
    published_at: str
    fetched_at: str
    source_id: str
    text: str = ""

@dataclass(frozen=True)
class ValidatedNews:
    source_id: str
    canonical_url: str
    published_at_ms: int
    age_minutes: float
    content_hash: str
    sentiment_score: float
    sentiment_label: str
    credibility_weight: float

@dataclass(frozen=True)
class NewsReport:
    accepted: tuple[ValidatedNews, ...]
    rejected: tuple[tuple[str, str], ...]
    aggregate_sentiment: float
    status: str

def _time_ms(value: str) -> int:
    try:
        parsed=datetime.fromisoformat(value.replace("Z","+00:00"))
    except (ValueError,TypeError) as exc:
        raise ValueError("timestamp must be ISO-8601 with timezone") from exc
    if parsed.tzinfo is None: raise ValueError("timestamp timezone is required")
    return int(parsed.astimezone(timezone.utc).timestamp()*1000)

class NewsIntelligenceAgent:
    """Only configured exact domains and externally verified source tiers are trusted."""
    def __init__(self, source_registry: dict[str,float], *, max_age_minutes: int = 360,
                 max_future_skew_minutes: int = 5):
        if not source_registry or any(not re.fullmatch(r"[a-z0-9.-]+",d) for d in source_registry):
            raise ValueError("source registry must contain exact hostnames")
        if any(not 0 < float(w) <= 1 for w in source_registry.values()):
            raise ValueError("source weights must be in (0,1]")
        self.registry={k.lower():float(v) for k,v in source_registry.items()}
        self.max_age_ms=max_age_minutes*60000; self.future_ms=max_future_skew_minutes*60000

    def analyze(self, items: list[NewsItem], *, now_ms: int) -> NewsReport:
        if now_ms <= 0 or len(items)>500: raise ValueError("invalid time or oversized news batch")
        accepted=[]; rejected=[]; seen=set()
        for item in items:
            try:
                parsed=urlparse(item.url)
                host=(parsed.hostname or "").lower()
                if parsed.scheme!="https" or host not in self.registry: raise ValueError("unapproved_source_domain")
                if parsed.username or parsed.password: raise ValueError("URL_credentials_forbidden")
                if parsed.port not in (None,443) or parsed.fragment: raise ValueError("noncanonical_url_port_or_fragment")
                if not item.source_id or len(item.source_id)>100: raise ValueError("missing_or_invalid_source_id")
                published=_time_ms(item.published_at); fetched=_time_ms(item.fetched_at)
                if fetched>now_ms+self.future_ms or fetched<0 or published>fetched+self.future_ms: raise ValueError("future_or_inconsistent_publication_time")
                age=now_ms-published
                if age< -self.future_ms or age>self.max_age_ms: raise ValueError("news_outside_freshness_window")
                if not item.title.strip() or len(item.title)>500 or len(item.text)>50000: raise ValueError("invalid_content_length")
                digest=sha256((item.title+"\n"+item.text).encode("utf-8")).hexdigest()
                if digest in seen: raise ValueError("duplicate_content")
                seen.add(digest)
                # Transparent lexical baseline, not a semantic/LLM interpretation.
                words=re.findall(r"[a-z]+", (item.title+" "+item.text).lower())
                positive={"approval","growth","surge","partnership","adoption","inflow","record","bullish","upgrade"}
                negative={"ban","hack","lawsuit","fraud","outflow","crash","decline","bearish","breach","warning"}
                pos=sum(w in positive for w in words); neg=sum(w in negative for w in words)
                score=(pos-neg)/max(pos+neg,1)
                label="positive" if score>0 else "negative" if score<0 else "neutral"
                accepted.append(ValidatedNews(item.source_id,item.url,published,age/60000,
                    digest,score,label,self.registry[host]))
            except Exception as exc:
                rejected.append((getattr(item,"source_id","unknown"),str(exc)))
        weight=sum(x.credibility_weight for x in accepted)
        aggregate=sum(x.sentiment_score*x.credibility_weight for x in accepted)/weight if weight else 0.0
        status="insufficient_verified_news" if len(accepted)<2 else "validated_news_available"
        return NewsReport(tuple(accepted),tuple(rejected),aggregate,status)