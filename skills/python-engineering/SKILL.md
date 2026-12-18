---
name: python-engineering
description: Use when building, debugging, testing, or packaging Python applications, automation, data pipelines, or services.
version: 1.0.0
status: draft
---

# Python Engineering

## Workflow

1. Inspect Python version, operating system, dependency manager, project layout, and supported runtime.
2. Reproduce the problem with a minimal, safe test case.
3. Use isolated environments and pinned, reviewed dependencies.
4. Add type hints, clear interfaces, structured logging, and explicit exception handling.
5. Validate external data and avoid shell injection, unsafe deserialization, and arbitrary code execution.
6. Separate configuration from code and keep secrets outside version control.
7. Add tests for normal, boundary, and failure cases.
8. Run formatter, linter, type checker, tests, and packaging/build checks actually configured by the project.

## Windows considerations

When targeting Windows, provide PowerShell-compatible commands and verify path quoting, encoding, permissions, and process cleanup. Do not assume Bash, WSL, Docker, or Unix utilities are installed.

## Deliverables

Maintainable source, tests, dependency lock/configuration, run instructions, and a verified result report.

## Purpose

Deliver reliable Python software with reproducible environments, explicit dependencies, and verifiable behavior.

## Validation

Run the project's configured formatter, linter, type checker, automated tests, and packaging checks. Record unavailable checks as not run, not passed.
