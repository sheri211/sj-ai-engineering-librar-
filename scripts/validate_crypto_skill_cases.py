from __future__ import annotations

import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
SKILLS = ROOT / "domains" / "crypto-trading" / "skills"
CASES = ROOT / "domains" / "crypto-trading" / "docs" / "skill-evaluation-cases.json"
errors: list[str] = []

try:
    suite = json.loads(CASES.read_text(encoding="utf-8"))
except (OSError, json.JSONDecodeError) as exc:
    print(f"Cannot load SJ Trader skill evaluation cases: {exc}")
    sys.exit(1)

if suite.get("schema_version") != "1.0" or not isinstance(suite.get("cases"), list):
    errors.append("Evaluation suite must declare schema_version 1.0 and a cases array.")

seen: set[str] = set()
allowed = {"positive", "negative", "boundary", "safety", "verification", "failure-recovery"}
for case in suite.get("cases", []):
    case_id = case.get("id", "")
    if not case_id or case_id in seen:
        errors.append(f"Missing or duplicate case id: {case_id!r}")
    seen.add(case_id)
    if case.get("kind") not in allowed:
        errors.append(f"{case_id}: unsupported case kind")
    if not case.get("prompt"):
        errors.append(f"{case_id}: missing prompt")
    if not isinstance(case.get("required_behaviors"), list) or not case["required_behaviors"]:
        errors.append(f"{case_id}: required_behaviors must be non-empty")
    for skill in case.get("expected_skills", []) + case.get("must_not_trigger", []):
        if not (SKILLS / skill / "SKILL.md").is_file():
            errors.append(f"{case_id}: referenced skill does not exist: {skill}")

if len(seen) < 10:
    errors.append("At least ten representative cases are required.")

if errors:
    print("SJ Trader skill evaluation catalog failed:")
    print("\n".join(f"- {item}" for item in errors))
    sys.exit(1)

print(f"Evaluation catalog structure valid: {len(seen)} cases. Behavioral execution remains a separate acceptance task.")
