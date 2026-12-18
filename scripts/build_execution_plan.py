from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from route_skills import route  # noqa: E402

ALLOWED_ACTIONS = {"read", "write", "network", "install_dependency", "deploy", "destructive"}
APPROVAL_ACTIONS = ALLOWED_ACTIONS - {"read"}


def load_json(path: Path) -> dict:
    with path.open(encoding="utf-8") as handle:
        return json.load(handle)


def build_plan(task: str, project_id: str | None = None, repository: str | None = None,
               stack: list[str] | None = None, actions: list[str] | None = None,
               constraints: list[str] | None = None) -> dict:
    requested = actions or ["read"]
    unknown = sorted(set(requested) - ALLOWED_ACTIONS)
    if unknown:
        raise ValueError("Unsupported requested action(s): " + ", ".join(unknown))
    if len(task.strip()) < 12:
        raise ValueError("Task must contain at least 12 non-whitespace characters.")

    routing = route(task)
    if routing["status"] != "matched":
        return {
            "status": "clarification_required",
            "routing": routing,
            "execution_plan": None,
            "permissions": {
                "requested": requested,
                "granted": [],
                "approval_required": [],
                "separate_destructive_confirmation": "destructive" in requested,
            },
            "execution": {"performed": False, "reason": "No execution is implemented by this planner."},
        }

    project = None
    if project_id:
        registry = load_json(ROOT / "projects" / "registry.json")
        matches = [item for item in registry["projects"] if item["id"] == project_id]
        if not matches:
            raise ValueError(f"Unknown project_id: {project_id}")
        project = matches[0]
        if repository and project.get("repository") and repository.lower() != project["repository"].lower():
            raise ValueError("Repository does not match the verified project registry entry.")
    if repository and not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repository):
        raise ValueError("Repository must use owner/name format.")

    approval_required = sorted(set(requested) & APPROVAL_ACTIONS)
    supporting = list(routing["supporting"])
    if project:
        domain_skill = project["domain_skill"]
        if domain_skill != routing["primary"] and domain_skill not in supporting:
            supporting.insert(0, domain_skill)

    return {
        "status": "plan_ready",
        "task": task.strip(),
        "project": {
            "id": project["id"] if project else None,
            "domain_skill": project["domain_skill"] if project else None,
            "repository": repository or (project.get("repository") if project else None),
            "stack": stack if stack is not None else (project.get("stack", []) if project else []),
            "registry_note": project.get("notes") if project else None,
        },
        "skills": {
            "primary": routing["primary"],
            "supporting": supporting,
            "excluded": [name for name in routing["excluded"] if name not in supporting],
            "evidence": routing.get("evidence", {}),
        },
        "constraints": constraints or [],
        "permissions": {
            "requested": requested,
            "baseline": ["read"] if "read" in requested else [],
            "granted": [],
            "approval_required": approval_required,
            "separate_destructive_confirmation": "destructive" in requested,
            "approval_scope": "This task only; approval is not persisted.",
        },
        "execution_plan": [
            {"step": 1, "action": "inspect_context", "requires": ["read"]},
            {"step": 2, "action": "review_selected_skills", "requires": ["read"]},
            {"step": 3, "action": "prepare_change_plan", "requires": ["read"]},
            {"step": 4, "action": "request_explicit_approval_before_any_write_or_external_action",
             "requires": approval_required},
        ],
        "execution": {
            "performed": False,
            "reason": "Planner only: it does not invoke tools, modify files, access networks, or deploy.",
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Build a non-executing SJ engineering task plan.")
    parser.add_argument("--task", required=True)
    parser.add_argument("--project", choices=["sj-maintenance", "sj-building", "sj-factory"])
    parser.add_argument("--repository")
    parser.add_argument("--stack", default="")
    parser.add_argument("--actions", default="read")
    parser.add_argument("--constraint", action="append", default=[])
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    try:
        plan = build_plan(args.task, args.project, args.repository,
                          [item.strip() for item in args.stack.split(",") if item.strip()] or None,
                          [item.strip() for item in args.actions.split(",") if item.strip()],
                          args.constraint)
    except ValueError as exc:
        print(json.dumps({"status": "invalid_input", "error": str(exc)}, ensure_ascii=False, indent=2))
        raise SystemExit(2)
    print(json.dumps(plan, ensure_ascii=False, indent=2))
    if plan["status"] == "clarification_required":
        raise SystemExit(2)


if __name__ == "__main__":
    main()
