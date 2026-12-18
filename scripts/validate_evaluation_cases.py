from __future__ import annotations

import pathlib
import sys

try:
    import yaml
except ImportError:
    print("PyYAML is required. Install with: python -m pip install PyYAML")
    sys.exit(2)

ROOT = pathlib.Path(__file__).resolve().parents[1]
CASE_FILE = ROOT / "tests" / "skill-evaluation-cases.yaml"
CATALOG = (ROOT / "skills" / "README.md").read_text(encoding="utf-8")
errors: list[str] = []

try:
    suite = yaml.safe_load(CASE_FILE.read_text(encoding="utf-8"))
except (OSError, yaml.YAMLError) as exc:
    print(f"Could not read evaluation cases: {exc}")
    sys.exit(2)

if not isinstance(suite, dict) or suite.get("version") != 1:
    errors.append("Evaluation suite must be a mapping with version: 1")

cases = suite.get("cases", []) if isinstance(suite, dict) else []
if not isinstance(cases, list) or not cases:
    errors.append("At least one evaluation case is required")

seen: set[str] = set()
for case in cases if isinstance(cases, list) else []:
    if not isinstance(case, dict):
        errors.append("Each case must be a mapping")
        continue
    case_id = case.get("id")
    if not isinstance(case_id, str) or not case_id:
        errors.append("Each case needs a non-empty id")
    elif case_id in seen:
        errors.append(f"Duplicate case id: {case_id}")
    else:
        seen.add(case_id)

    if not isinstance(case.get("prompt"), str) or not case["prompt"].strip():
        errors.append(f"{case_id}: missing prompt")
    primary = case.get("expected_primary")
    if not isinstance(primary, str) or f"({primary}/SKILL.md)" not in CATALOG:
        errors.append(f"{case_id}: expected_primary is not in the skill catalog")

    supporting = case.get("expected_supporting", [])
    if not isinstance(supporting, list):
        errors.append(f"{case_id}: expected_supporting must be a list")
    else:
        for name in supporting:
            if f"({name}/SKILL.md)" not in CATALOG:
                errors.append(f"{case_id}: supporting skill {name!r} is not in the skill catalog")

if errors:
    print("Evaluation case validation failed:")
    print("\\n".join(f"- {error}" for error in errors))
    sys.exit(1)

print(f"Validated {len(cases)} routing evaluation cases.")
