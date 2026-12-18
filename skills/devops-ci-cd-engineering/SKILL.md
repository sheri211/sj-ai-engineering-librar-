---
name: devops-ci-cd-engineering
description: Use when creating or improving build pipelines, GitHub Actions, deployment automation, artifact generation, observability, or rollback processes.
version: 1.0.0
status: draft
---

# DevOps and CI/CD Engineering

## Purpose
Create reproducible, secure and observable delivery pipelines for software projects.

## Workflow
1. Inspect existing workflows, package managers, lockfiles, runtime versions and deployment targets.
2. Define separate jobs for validation, tests, security checks, builds and release publishing.
3. Pin third-party actions to reviewed immutable references when practical; apply least-privilege workflow permissions.
4. Cache dependencies safely and use lockfile-enforced installation.
5. Keep secrets in GitHub Actions secrets or approved secret stores; never echo or commit them.
6. Use matrix builds only where runners and platform toolchains support them.
7. Upload artifacts with deterministic names, version and commit metadata.
8. Separate pull-request validation from trusted release publishing.
9. Add concurrency controls, timeouts, failure summaries and retention policies.
10. Document rollback, recovery and release verification.

## Deliverables
Workflow YAML, environment matrix, artifact manifest, secret inventory (names only), deployment/rollback instructions and CI status report.

## Validation
Validate workflow syntax, run local checks where possible, inspect GitHub Actions results and download/inspect produced artifacts. Confirm permissions are minimal and secrets are not present in logs or repository content.

## Failure modes
Do not claim deployment because a workflow file exists. Do not publish from untrusted pull-request contexts. Do not bypass failing checks to obtain a green badge.
