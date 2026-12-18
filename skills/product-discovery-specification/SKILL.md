---
name: product-discovery-specification
description: Use when translating an app idea or feature request into validated product requirements, user journeys, scope, and acceptance criteria.
version: 1.0.0
status: draft
---

# Product Discovery and Specification

## Purpose
Turn a natural-language request into an implementable, testable product specification without silently expanding scope.

## Workflow
1. State the problem, target users, user roles and measurable outcome.
2. Map primary and exception user journeys.
3. Separate functional requirements, non-functional requirements, constraints and out-of-scope items.
4. Define data ownership, source of truth, retention, privacy classification and offline/sync expectations.
5. Define accessibility, localization, RTL/LTR, responsive behavior and supported platform versions.
6. Write acceptance criteria in Given/When/Then form where useful.
7. Rank scope by must/should/could and identify dependencies and delivery risks.
8. Record assumptions with confidence and validation method; never disguise assumptions as facts.

## Required deliverables
- Product brief and scope boundary.
- Role/permission matrix.
- User-flow inventory.
- Functional and non-functional requirements.
- Acceptance criteria and traceability matrix.
- Open questions, assumptions and risks.

## Validation
Every must-have requirement has a unique ID, owner or responsible module, acceptance criterion and verification method. No contradictory role, data, platform or business rules remain unresolved.

## Failure modes
Do not invent customer research, market validation, legal compliance, data availability or stakeholder approval. Escalate only genuinely blocking unknowns.
