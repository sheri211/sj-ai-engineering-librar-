---
name: sj-engineering-router
description: Use for any SJ product request that involves software planning, UI/UX, coding, debugging, testing, GitHub changes, automation, or release; routes work to the maintained SJ Engineering Library.
---

# SJ Engineering Router

## Purpose
Make the SJ Engineering Library discoverable to Codex and provide a single entry point for routing across its specialist skills.

## Workflow
1. Inspect the current repository and read its `AGENTS.md`, if present.
2. Read `skills/README.md` and `docs/agent-routing.md` from the SJ AI Engineering Library repository when it is available in the workspace.
3. Select the smallest set of relevant specialist skills. Read their complete `SKILL.md` files before implementation.
4. For end-to-end product work, always include `skills/autonomous-product-engineering/SKILL.md`.
5. Follow the controlled-autonomy approval gates: routine reversible work may proceed; public releases, paid resources, destructive operations, production data, credentials, and security/access changes require explicit approval.
6. Run the library validator and project-specific tests; report observed evidence and blockers.

## Library location
Canonical GitHub repository: `https://github.com/sheri211/sj-ai-engineering-librar-`.

The canonical specialist catalog is under `skills/`. This router is intentionally stored under `.agents/skills/` so Codex can discover it automatically when the repository is checked out and Codex is launched from the repository or a descendant directory.

## Constraints
A skill selects procedures; it does not grant GitHub, shell, network, cloud, signing, or deployment permissions. Do not claim a tool is connected unless it is available in the current session. Never invent tests, APIs, build artifacts, or release URLs.
