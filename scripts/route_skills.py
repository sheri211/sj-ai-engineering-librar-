from __future__ import annotations
import argparse, json, re
from dataclasses import dataclass

@dataclass(frozen=True)
class Skill:
    name: str
    terms: tuple[str, ...]

SKILLS = (
    Skill("react-engineering", ("react", "jsx", "hooks", "react component", "react state", "react form")),
    Skill("nodejs-engineering", ("node.js", "nodejs", "express", "npm", "node server", "event loop", "node endpoint")),
    Skill("postgresql-engineering", ("postgres", "postgresql", "sql schema", "database migration", "sql index", "row level security", "query plan")),
    Skill("software-architecture", ("architecture", "system design", "modular monolith", "microservices", "adr", "system boundary", "c4 model")),
    Skill("devops-supply-chain", ("ci/cd", "github actions", "deployment", "devops", "supply chain", "sbom", "pipeline", "release workflow")),
    Skill("sj-maintenance-domain", ("sj maintenance", "vehicle", "vin", "obd", "dtc", "ecu", "workshop", "automotive", "diagnostic adapter")),
    Skill("sj-building-domain", ("sj building", "building management", "property management", "resident", "tenant", "service charge", "building invoice", "maintenance ticket")),
    Skill("sj-factory-inventory-domain", ("sj factory", "warehouse", "inventory", "raw material", "work in progress", "finished goods", "stock transfer", "production order")),
    Skill("application-security", ("security review", "owasp", "authentication", "authorization", "xss", "csrf", "threat model", "vulnerability")),
    Skill("testing-strategy", ("test strategy", "unit test", "integration test", "regression test", "test coverage", "quality gate")),
)
DOMAIN_TERMS = {
    "sj-maintenance-domain": ("vehicle", "vin", "obd", "dtc", "ecu", "automotive", "diagnostic"),
    "sj-building-domain": ("building", "property", "resident", "tenant", "service charge", "unit"),
    "sj-factory-inventory-domain": ("warehouse", "inventory", "raw material", "stock", "production", "finished goods"),
}
def route(task: str, max_skills: int = 4) -> dict:
    normalized = re.sub(r"\s+", " ", task.lower()).strip()
    if len(normalized) < 12 or normalized in {"make it better", "fix it", "build the app"}:
        return {"status":"clarification_required","primary":None,"supporting":[],"excluded":[s.name for s in SKILLS],"reason":"Task lacks a clear domain or outcome."}
    scores=[]
    for skill in SKILLS:
        hits=[term for term in skill.terms if term in normalized]
        if hits:
            score=sum(1+min(len(term.split()),3) for term in hits)
            scores.append((score,skill.name,hits))
    scores.sort(key=lambda x:(-x[0],x[1]))
    if not scores or scores[0][0] < 2:
        return {"status":"clarification_required","primary":None,"supporting":[],"excluded":[s.name for s in SKILLS],"reason":"No skill matched with sufficient confidence."}
    domains=[name for name,terms in DOMAIN_TERMS.items() if any(term in normalized for term in terms)]
    if len(domains)>1:
        return {"status":"clarification_required","primary":None,"supporting":[],"excluded":[],"reason":"Multiple distinct business domains detected; clarify the target workflow."}
    primary=scores[0][1]
    supporting=[name for score,name,_ in scores[1:] if score>=2][:max(0,max_skills-1)]
    selected={primary,*supporting}
    return {"status":"matched","primary":primary,"supporting":supporting,"excluded":[s.name for s in SKILLS if s.name not in selected],
            "evidence":{name:hits for _,name,hits in scores[:max_skills]},"reason":"Deterministic keyword routing; confirm fit against repository context before acting."}
def main():
    parser=argparse.ArgumentParser(description="Conservative deterministic SJ skill router.")
    parser.add_argument("--task",required=True); parser.add_argument("--max-skills",type=int,default=4); parser.add_argument("--json",action="store_true")
    args=parser.parse_args(); result=route(args.task,args.max_skills)
    print(json.dumps(result,ensure_ascii=False,indent=2))
    if result["status"]=="clarification_required": raise SystemExit(2)
if __name__=="__main__": main()
