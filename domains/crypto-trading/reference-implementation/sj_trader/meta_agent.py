"""Evidence-weighted agent council. It emits advisory decisions, never orders."""
from __future__ import annotations
from dataclasses import dataclass
from decimal import Decimal

@dataclass(frozen=True)
class AgentEvidence:
    name: str
    direction: str
    score: Decimal
    reliability: Decimal
    observed_at_ms: int
    evidence_count: int
    status: str = "ok"
    provenance_verified: bool = False
    independence_group: str = ""
    evidence_fingerprint: str = ""

@dataclass(frozen=True)
class MetaDecision:
    action: str
    score: Decimal
    confidence: Decimal
    agreement: Decimal
    contributions: tuple[tuple[str, Decimal], ...]
    abstentions: tuple[str, ...]
    reasons: tuple[str, ...]

class MetaAgent:
    """Weighted advisory council; provenance and distinct source groups are mandatory."""
    def __init__(self, weights: dict[str, Decimal | str], *, max_age_ms: int = 15000,
                 min_agents: int = 3, min_confidence: Decimal | str = "0.60",
                 min_agreement: Decimal | str = "0.60",
                 trusted_independence_groups: tuple[str, ...] | set[str] | frozenset[str] = ()):
        self.weights={k:Decimal(str(v)) for k,v in weights.items()}
        self.max_age_ms=max_age_ms; self.min_agents=min_agents
        self.min_confidence=Decimal(str(min_confidence)); self.min_agreement=Decimal(str(min_agreement))
        if isinstance(trusted_independence_groups, str):
            raise ValueError("trusted independence groups must be a collection of exact group IDs")
        groups=tuple(trusted_independence_groups)
        if any(not isinstance(group,str) or not group.strip() for group in groups):
            raise ValueError("trusted independence group IDs must be non-empty strings")
        self.trusted_independence_groups=frozenset(groups)
        if not self.weights or any(not v.is_finite() or v<=0 for v in self.weights.values()):
            raise ValueError("agent weights must be finite and positive")
        if max_age_ms<=0 or not 1<=min_agents<=len(weights): raise ValueError("invalid agent council limits")
        if not 0<self.min_confidence<=1 or not 0<self.min_agreement<=1: raise ValueError("invalid decision thresholds")

    def evaluate(self, evidence: list[AgentEvidence], *, now_ms: int) -> MetaDecision:
        if now_ms<=0: raise ValueError("valid now_ms is required")
        seen=set(); candidates=[]; abstentions=[]
        for item in evidence:
            if item.name in seen: raise ValueError("duplicate agent evidence")
            seen.add(item.name)
            if item.name not in self.weights: abstentions.append(item.name+":unconfigured"); continue
            if item.direction not in ("bullish","bearish","neutral") or item.status!="ok":
                abstentions.append(item.name+":invalid_or_unavailable"); continue
            if (item.provenance_verified is not True or not isinstance(item.independence_group, str)
                    or not item.independence_group.strip() or not isinstance(item.evidence_fingerprint, str)
                    or not item.evidence_fingerprint.strip()):
                abstentions.append(item.name+":unverified_provenance"); continue
            if item.independence_group not in self.trusted_independence_groups:
                abstentions.append(item.name+":untrusted_independence_group"); continue
            if item.observed_at_ms>now_ms or now_ms-item.observed_at_ms>self.max_age_ms:
                abstentions.append(item.name+":stale"); continue
            try:
                score=Decimal(str(item.score)); reliability=Decimal(str(item.reliability))
                valid=(item.evidence_count>=1 and score.is_finite() and reliability.is_finite()
                       and Decimal(0)<=score<=Decimal(1) and Decimal(0)<=reliability<=Decimal(1))
            except Exception:
                valid=False
            if not valid:
                abstentions.append(item.name+":invalid_evidence"); continue
            if reliability==0: abstentions.append(item.name+":zero_reliability"); continue
            direction=Decimal(1) if item.direction=="bullish" else Decimal(-1) if item.direction=="bearish" else Decimal(0)
            weight=self.weights[item.name]*reliability
            candidates.append((item.name,direction*score,weight,item.independence_group,item.evidence_fingerprint))
        # One vote per independently verified source group. If multiple agents
        # consume the same underlying source, none of those votes is counted;
        # the council must not manufacture independence by duplicating models.
        group_counts={}
        fingerprint_groups={}
        for name,signal,weight,group,fingerprint in candidates:
            group_counts[group]=group_counts.get(group,0)+1
            fingerprint_groups.setdefault(fingerprint,set()).add(group)
        accepted=[]
        for name,signal,weight,group,fingerprint in candidates:
            if group_counts[group] != 1:
                abstentions.append(name+":correlated_source_group")
                continue
            if len(fingerprint_groups[fingerprint]) != 1:
                abstentions.append(name+":conflicting_evidence_fingerprint")
                continue
            accepted.append((name,signal,weight))
        if len(accepted)<self.min_agents:
            return MetaDecision("ABSTAIN",Decimal(0),Decimal(0),Decimal(0),(),tuple(abstentions),("insufficient_independent_agents",))
        total=sum((w for _,_,w in accepted),Decimal(0))
        score=sum((s*w for _,s,w in accepted),Decimal(0))/total
        active=sum((w for _,s,w in accepted if s!=0),Decimal(0))
        dominant=sum((w for _,s,w in accepted if s*score>0),Decimal(0))
        agreement=dominant/active if active else Decimal(0)
        confidence=abs(score)
        reasons=[]
        if confidence<self.min_confidence: reasons.append("weighted_confidence_below_threshold")
        if agreement<self.min_agreement: reasons.append("agent_disagreement")
        if not active: reasons.append("all_agents_neutral")
        action="ABSTAIN" if reasons else "BULLISH_BIAS" if score>0 else "BEARISH_BIAS"
        return MetaDecision(action,score,confidence,agreement,
            tuple((name, (s*w)/total) for name,s,w in accepted),tuple(abstentions),tuple(reasons))