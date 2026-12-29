# SJ Engineering Agent Contract

This repository is the authoritative source for reusable SJ engineering skills and delivery rules.

## Mandatory behavior
- Treat a request to build an application as an end-to-end product delivery task, not a code-snippet task.
- Inspect the target repository before changing it. Preserve existing architecture and user work; never overwrite blindly.
- Select skills from `.agents/skills/` (which maps to the canonical `skills/` catalog) using `docs/agent-routing.md`. For all UI work, also read `cross-platform-ui-quality` from `skills/cross-platform-ui-quality/SKILL.md` and follow `docs/cross-product-ui-quality-standard.md`; for SJ Trader follow `domains/crypto-trading/docs/ui-quality-standard.md`.
- Work autonomously through discovery, specification, architecture, UX, implementation, tests, security, documentation, CI and release preparation.
- Use real integrations and real data. Never invent APIs, credentials, test results, build artifacts, device compatibility or release URLs.
- Prefer small, reviewable commits and keep changes scoped to the requested product.
- Keep a decision log for material architecture and dependency choices.
- If a platform requires unavailable hardware, certificates, paid accounts, signing identities or human approval, complete all feasible work and state the exact blocker. Do not mark that platform complete.
- Never expose secrets. Use GitHub Actions secrets or the platform's secure secret store; never commit credentials.
- Do not execute destructive production operations, publish paid resources, spend money, change access controls or perform irreversible release actions without explicit approval.
- For safety-critical, vehicle-control, financial, legal or personal-data workflows, require authoritative evidence and appropriate human review.

## Definition of done
A deliverable is complete only when:
1. Acceptance criteria are mapped to implemented behavior.
2. Relevant automated tests have run and results are reported.
3. Build artifacts exist for each claimed platform, or blockers are explicitly listed.
4. Security, dependency and licensing checks are reported.
5. Documentation and setup instructions match the actual implementation.
6. GitHub changes are committed and the final repository/release URLs are verified.

## Reporting
Always report: changed files, commit/PR/release links, checks run with outcomes, remaining risks/blockers, and exact next action for the user. Distinguish implemented, tested, built, signed and published states.
