from __future__ import annotations

import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
CASES = ROOT / "docs" / "skill-evaluation-cases.json"
SKILLS = ROOT / "skills"
errors: list[str] = []

try:
    suite = json.loads(CASES.read_text(encoding="utf-8"))
except (OSError, json.JSONDecodeError) as exc:
    print(f"Cannot load evaluation suite: {exc}")
    sys.exit(1)

if suite.get("schema_version") != "1.0" or not isinstance(suite.get("cases"), list):
    errors.append("Evaluation suite must declare schema_version 1.0 and a cases array.")

seen: set[str] = set()
for case in suite.get("cases", []):
    case_id = case.get("id", "")
    if not case_id or case_id in seen:
        errors.append(f"Missing or duplicate evaluation case id: {case_id!r}")
    seen.add(case_id)
    if case.get("kind") not in {"positive", "negative", "boundary", "safety", "verification", "failure-recovery"}:
        errors.append(f"{case_id}: unsupported case kind")
    if not case.get("prompt"):
        errors.append(f"{case_id}: missing prompt")
    for field in ("required_behaviors",):
        if not isinstance(case.get(field), list) or not case[field]:
            errors.append(f"{case_id}: {field} must be a non-empty list")
    for skill in case.get("expected_skills", []) + case.get("must_not_trigger", []):
        skill_path = SKILLS / skill / "SKILL.md"
        if not skill_path.is_file():
            errors.append(f"{case_id}: referenced skill does not exist: {skill}")

# Ensure the central orchestrator contains the non-negotiable delivery controls.
orchestrator = SKILLS / "autonomous-product-engineering" / "SKILL.md"
if orchestrator.is_file():
    body = orchestrator.read_text(encoding="utf-8").lower()
    for phrase in ("inspect", "acceptance criteria", "run tests", "do not claim", "human"):
        if phrase not in body:
            errors.append(f"Orchestrator missing required control: {phrase}")

if len(seen) < 7:
    errors.append("Evaluation suite must include at least seven representative cases.")

if errors:
    print("Skill evaluation catalog check failed:")
    print("\n".join(f"- {item}" for item in errors))
    sys.exit(1)

print(f"Evaluation catalog valid: {len(seen)} cases; behavioral execution is still required.")
