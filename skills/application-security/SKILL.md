---
name: application-security
description: Use when reviewing application security, authentication, authorization, data handling, dependencies, threat models, or release hardening.
version: 1.0.0
status: draft
---

# Application Security

## Workflow

1. Identify assets, actors, trust boundaries, entry points, and abuse cases.
2. Threat-model authentication, authorization, session handling, input processing, storage, network calls, and administration.
3. Validate authorization server-side and deny by default.
4. Protect secrets and sensitive data in transit, at rest, backups, logs, and exports.
5. Review dependency provenance, versions, known vulnerabilities, and license obligations.
6. Apply secure defaults, least privilege, rate limits, and safe error handling.
7. Test access-control failures and common injection, path traversal, and request-forgery risks as applicable.
8. Document residual risk and remediation owners.

## Release gate

No known exposed secrets, no unreviewed critical dependency issue, no unrestricted administrative path, and no sensitive data in logs or test fixtures. Risk acceptance must be explicit and documented.

## Safety

Do not run destructive security tests against systems without authorization. Never publish exploit details or real credentials in this repository.

## Purpose

Reduce application risk through threat-aware design, least privilege, secure data handling, and verifiable release controls.

## Validation

Review access-control tests, dependency findings, secret scanning, logging behavior, and documented residual risks before release.
