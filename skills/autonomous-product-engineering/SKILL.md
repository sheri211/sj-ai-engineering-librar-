---
name: autonomous-product-engineering
description: Use when the user asks to build, finish, modernize, or release an application or software product end to end across one or more platforms.
version: 1.0.0
status: draft
---

# Autonomous Product Engineering

## Purpose
Orchestrate the complete software-product lifecycle for SJ projects. This skill coordinates specialist skills; it does not replace them or grant permissions.

## Trigger
Use for requests such as "build this app", "complete the product", "make it production-ready", "ship the final version", or equivalent. Do not use for a small isolated code question or a documentation-only edit.

## Required inputs
Extract product goal, users and roles, platforms, core workflows, data sources, integrations, constraints, language/RTL needs, security/privacy requirements, budget/hosting constraints, and acceptance criteria. Ask only for a blocking unknown; otherwise record a reversible assumption.

## Workflow
1. **Inspect**: identify the exact repository, default branch, current architecture, status, tests, CI, open issues and existing user changes. Never assume a repository name or clean working tree.
2. **Discover**: create a concise problem statement, user journeys, functional requirements, non-functional requirements and explicit exclusions.
3. **Route skills**: select one primary domain skill and only the supporting skills needed. Read each selected skill before implementation.
4. **Plan**: define architecture, modules, data model, API contracts, threat model, platform strategy, milestones and a dependency map. Record decisions and trade-offs.
5. **Design**: create information architecture, design tokens, responsive layouts, interaction states, accessibility and localization rules before broad UI implementation.
6. **Implement**: build vertical slices that connect UI, business logic, persistence and integrations. Use typed contracts, migrations, observability and error handling. Avoid placeholder success states and fake integrations.
7. **Verify continuously**: run tests, format/lint/type checks, unit/integration/E2E suites, security/dependency/license checks and platform builds as appropriate. Fix failures before proceeding.
8. **Release prepare**: configure reproducible CI, artifact naming, versioning, changelog, signing requirements and rollback notes. Do not fabricate signed or published artifacts.
9. **Publish**: publish only to destinations authorized by the user and only when credentials, signing and approval requirements are satisfied.
10. **Handoff**: provide verified repository, commit, PR and release links; installation steps; test evidence; limitations; and remaining blockers.

## Autonomy policy
- Proceed without asking about routine reversible implementation choices.
- Ask before destructive changes, paid services, production data changes, public releases, permission changes, or actions with legal/safety consequences. These actions require explicit human approval.
- If credentials or hardware are unavailable, continue all independent work and report the blocker precisely.
- A GitHub commit is not a release. A successful CI job is not proof of device-level behavior.

## Deliverables
Requirements and acceptance matrix, architecture decision records, implementation, tests, security notes, CI configuration, platform build matrix, release notes and handoff report.

## Validation
Check that every acceptance criterion maps to code and a test or a documented manual verification. Confirm the working tree/branch state, inspect the final diff, run repository checks, and verify all URLs and artifacts from the actual GitHub response.

## Failure modes
Stop and report when repository access is missing, the target is ambiguous, a required external system is inaccessible, an operation is destructive without approval, or evidence contradicts an assumption. Do not claim completion based on generated code alone.
