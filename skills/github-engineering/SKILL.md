---
name: github-engineering
description: Use when managing Git repositories, branches, commits, pull requests, releases, Actions workflows, or repository security settings.
version: 1.0.0
status: draft
---

# GitHub Engineering

## Workflow

1. Confirm repository identity, owner, default branch, visibility, and available permissions.
2. Inspect working tree, branch state, existing files, workflows, and repository conventions.
3. Prefer focused branches and small, reviewable commits for non-trivial work.
4. Never overwrite an existing file without reading its current content and understanding the change.
5. Keep tokens and secrets out of code, logs, commits, and workflow output.
6. Use least-privilege workflow permissions and pin third-party actions to reviewed immutable references where practical.
7. Add CI checks for formatting, tests, builds, and security scanning appropriate to the project.
8. Verify the resulting commit, branch, workflow run, and release asset before reporting completion.

## Deliverables

Change summary, commit/branch reference, verification evidence, and any remaining blockers.

## Failure modes

A successful API request is not proof that a workflow passed or an artifact is installable. Do not claim a release exists unless the release and its assets have been inspected.

## Purpose

Manage repository changes and automation with traceable commits, least-privilege permissions, and verified outcomes.

## Validation

Inspect the resulting commit and changed paths; confirm required checks and workflow runs actually completed. Verify release assets independently before describing a release as available.
