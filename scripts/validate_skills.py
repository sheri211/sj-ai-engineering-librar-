from __future__ import annotations

import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
SKILLS = ROOT / "skills"
ALLOWED_STATUS = {"draft", "reviewed", "validated", "stable", "deprecated"}
REQUIRED_HEADINGS = ("purpose", "workflow", "validation")
NAME_PATTERN = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
SEMVER_PATTERN = re.compile(r"^\d+\.\d+\.\d+$")
LINK_PATTERN = re.compile(r"! ?\[[^\]]*\]\(([^)]+)\)|\[[^\]]+\]\(([^)]+)\)")

errors: list[str] = []
skill_files = sorted(SKILLS.glob("*/SKILL.md"))
if not skill_files:
    errors.append("No skills found under skills/*/SKILL.md")

seen_names: set[str] = set()
for path in skill_files:
    content = path.read_text(encoding="utf-8")
    relative = path.relative_to(ROOT).as_posix()
    if not content.startswith("---\n"):
        errors.append(f"{relative}: missing YAML frontmatter")
        continue
    parts = content.split("---", 2)
    if len(parts) != 3:
        errors.append(f"{relative}: malformed YAML frontmatter")
        continue

    metadata: dict[str, str] = {}
    for line in parts[1].splitlines():
        if ":" not in line:
            continue
        key, value = line.split(":", 1)
        metadata[key.strip()] = value.strip().strip("\\\"'")

    for key in ("name", "description", "version", "status"):
        if not metadata.get(key):
            errors.append(f"{relative}: missing metadata field {key}")

    name = metadata.get("name", "")
    if name and not NAME_PATTERN.fullmatch(name):
        errors.append(f"{relative}: invalid skill name {name!r}")
    if name in seen_names:
        errors.append(f"{relative}: duplicate skill name {name!r}")
    if name:
        seen_names.add(name)
    if name and name != path.parent.name:
        errors.append(f"{relative}: directory name must match metadata name {name!r}")

    description = metadata.get("description", "")
    if len(description) < 20:
        errors.append(f"{relative}: description must be at least 20 characters")
    version = metadata.get("version", "")
    if version and not SEMVER_PATTERN.fullmatch(version):
        errors.append(f"{relative}: version must use MAJOR.MINOR.PATCH")
    if metadata.get("status") not in ALLOWED_STATUS:
        errors.append(f"{relative}: invalid status")

    body = parts[2].lower()
    for heading in REQUIRED_HEADINGS:
        if not re.search(r"^#+\s+.*" + re.escape(heading) + r".*$", body, re.M):
            errors.append(f"{relative}: missing required section {heading!r}")

# Validate relative Markdown links in repository documentation and skills.
for path in sorted(ROOT.rglob("*.md")):
    if ".git" in path.parts:
        continue
    content = path.read_text(encoding="utf-8")
    for match in LINK_PATTERN.finditer(content):
        target = next((group for group in match.groups() if group), "").strip()
        if not target or target.startswith(("http://", "https://", "mailto:", "#")):
            continue
        target = target.split("#", 1)[0].split("?", 1)[0]
        if not target:
            continue
        resolved = (path.parent / target).resolve()
        if not resolved.exists():
            errors.append(f"{path.relative_to(ROOT).as_posix()}: broken local link {target!r}")

if errors:
    print("Skill library validation failed:")
    print("\n".join(f"- {error}" for error in errors))
    sys.exit(1)

print(f"Validated {len(skill_files)} skill files and local Markdown links.")
