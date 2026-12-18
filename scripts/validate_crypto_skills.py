from __future__ import annotations

import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
SKILLS = ROOT / "domains" / "crypto-trading" / "skills"
REQUIRED = ("purpose", "workflow", "validation")
NAME = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
errors: list[str] = []
files = sorted(SKILLS.glob("*/SKILL.md"))
if not files:
    errors.append("No crypto trading skills found.")

seen: set[str] = set()
for path in files:
    rel = path.relative_to(ROOT).as_posix()
    content = path.read_text(encoding="utf-8")
    if not content.startswith("---\n"):
        errors.append(f"{rel}: missing YAML frontmatter")
        continue
    parts = content.split("---", 2)
    if len(parts) != 3:
        errors.append(f"{rel}: malformed frontmatter")
        continue
    meta = {}
    for line in parts[1].splitlines():
        if ":" in line:
            key, value = line.split(":", 1)
            meta[key.strip()] = value.strip().strip("\"'")
    for key in ("name", "description", "version", "status"):
        if not meta.get(key):
            errors.append(f"{rel}: missing metadata {key}")
    name = meta.get("name", "")
    if name and not NAME.fullmatch(name):
        errors.append(f"{rel}: invalid name {name}")
    if name and name != path.parent.name:
        errors.append(f"{rel}: directory/name mismatch")
    if name in seen:
        errors.append(f"{rel}: duplicate name {name}")
    seen.add(name)
    if len(meta.get("description", "")) < 20:
        errors.append(f"{rel}: description too short")
    version = meta.get("version", "")
    if version and (len(version.split(".")) != 3 or not all(part.isdigit() for part in version.split("."))):
        errors.append(f"{rel}: version must be MAJOR.MINOR.PATCH")
    if meta.get("status") not in {"draft", "reviewed", "validated", "stable", "deprecated"}:
        errors.append(f"{rel}: invalid status")
    body = parts[2].lower()
    headings = [line.lstrip("# ").strip().lower() for line in body.splitlines() if line.startswith("#")]
    for heading in REQUIRED:
        if not any(heading in item for item in headings):
            errors.append(f"{rel}: missing section {heading}")
    if "no order authority" not in body and "no order" not in body and "live" not in body:
        errors.append(f"{rel}: must state execution/live boundary")

if errors:
    print("Crypto skill validation failed:")
    print("\n".join(f"- {e}" for e in errors))
    sys.exit(1)
print(f"Validated {len(files)} crypto-trading skills and metadata/section controls.")
