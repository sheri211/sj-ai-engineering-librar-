---
name: windows-powershell-engineering
description: Use when automating Windows administration, development setup, diagnostics, packaging, or repeatable workflows with PowerShell.
version: 1.0.0
status: draft
---

# Windows and PowerShell Engineering

## Purpose
Provide safe, repeatable Windows-native procedures with exact paths, prerequisites, and verification.

## Workflow
1. Identify Windows edition/build, PowerShell edition/version, current directory, permissions, and target shell (PowerShell versus CMD).
2. Prefer built-in commands and documented modules; verify module availability and command parameters before use.
3. Quote paths containing spaces and use explicit working directories.
4. Make scripts idempotent where possible and support clear error handling with terminating errors when appropriate.
5. Explain administrator requirements before elevation; do not elevate by default.
6. For file changes, create backups or use temporary output and atomic replacement where practical.
7. Avoid destructive wildcard operations; preview targets before deletion or overwrite.
8. Provide a verification command and expected observable result after each meaningful operation.

## Deliverables
Copy-ready commands, prerequisites, exact paths, safe rollback steps, and verification output expectations.

## Validation
Test commands in the stated PowerShell version and a non-production directory. Distinguish commands executed from commands merely provided.

## Failure modes
Do not mix CMD and PowerShell syntax. Do not assume Unix utilities, WSL, Docker, or administrator access. Do not hide errors by piping everything to null or using broad catch blocks.

## Security
Do not expose tokens in command history or logs. Avoid downloading and executing remote scripts without inspection and integrity verification. Restrict execution policy changes to the narrowest justified scope.
