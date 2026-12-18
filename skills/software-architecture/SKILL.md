---
name: software-architecture
description: Use when defining system boundaries, architecture decisions, deployment topology, integration contracts, quality attributes, and evolution strategy.
version: 1.1.0
status: draft
---

# Software Architecture

## Purpose
Choose architecture from verified requirements, quality attributes, constraints, and operational realities rather than fashion or premature abstraction.

## Workflow
1. Identify actors, business capabilities, critical workflows, data ownership, external systems, constraints, and measurable non-functional requirements.
2. Define system context and trust boundaries. Model containers and components at a level useful to the team; use C4 views where they clarify decisions.
3. Compare architecture options against quality attributes: security, availability, latency, scalability, maintainability, portability, cost, and recoverability.
4. Prefer the simplest design that satisfies measured needs. Do not default to microservices, event sourcing, or distributed infrastructure without a concrete driver.
5. Define module boundaries, dependency direction, API/event contracts, data ownership, consistency model, and failure semantics.
6. Record consequential choices as ADRs: context, decision, alternatives, consequences, date, and revisit triggers.
7. Threat-model sensitive flows and map controls to trust boundaries.
8. Plan migration/evolution: compatibility, data migration, observability, rollback, and ownership.
9. Validate architecture with a vertical slice or representative prototype where uncertainty is high.

## Deliverables
Context/container/component views as useful, ADRs, interface contracts, quality-attribute scenarios, threat model, and evolution plan.

## Validation
Check that each critical quality attribute has a measurable scenario and verification method. Review failure modes, ownership, security boundaries, deployment assumptions, and migration paths with implementers.

## Failure modes
Do not present diagrams as proof of correctness. Avoid architecture astronautics, shared database coupling across independently deployed services, and unmeasured scalability claims.

## Sources
- C4 Model: https://c4model.com/
- C4 FAQ and applicability: https://c4model.com/faq
- OWASP Secure Application Development: https://cheatsheetseries.owasp.org/cheatsheets/Secure_Application_Development_Cheat_Sheet.html
