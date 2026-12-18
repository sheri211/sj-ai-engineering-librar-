---
name: software-architecture
description: Use when designing or reviewing application architecture, module boundaries, data flows, integrations, deployment topology, or major technical decisions.
version: 1.0.0
status: draft
---

# Software Architecture

## Purpose

Produce an architecture that is implementable, testable, secure, and appropriate to the product's actual scale and constraints.

## When to use

Use for new systems, major refactors, platform decisions, service boundaries, offline synchronization, and integration design.

## When not to use

Do not use this as a substitute for detailed domain analysis, threat modeling, or safety-critical engineering review.

## Required inputs

Product goals, users and roles, platforms, data sensitivity, expected scale, offline requirements, integrations, budget/operational constraints, and existing repository state. If critical inputs are missing, list them rather than silently assuming.

## Workflow

1. Inspect the existing codebase and deployment constraints before proposing changes.
2. Translate product goals into functional and non-functional requirements.
3. Identify trust boundaries, data ownership, lifecycle, and failure conditions.
4. Compare viable architecture options with explicit trade-offs.
5. Define module boundaries, interfaces, persistence, synchronization, and observability.
6. Plan migrations and backward compatibility.
7. Define test strategy, deployment, backup, recovery, and rollback.
8. Record decisions as concise ADRs with status and rationale.

## Deliverables

Context diagram, component/module map, data-flow description, key interface contracts, ADRs, migration plan, and measurable acceptance criteria.

## Validation

Check that every requirement maps to a component and test; every external dependency has an owner and failure behavior; sensitive data has an access policy; and deployment/rollback steps are feasible.

## Failure modes

Avoid premature microservices, duplicated sources of truth, hidden coupling, unbounded background jobs, and architecture based on hypothetical scale. Revisit decisions when measured constraints change.

## Safety and security

Threat-model authentication, authorization, secrets, data export, synchronization conflicts, and administrative actions. Never expose private data in logs.

## Sources

Use current official platform and framework documentation during implementation. Record exact versions and access dates in project-specific decisions.
