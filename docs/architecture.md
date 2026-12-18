# Repository Architecture

## Purpose

This repository stores reusable instructions and engineering controls. It does not host runtime services, AI model weights, user credentials, or application source code for SJ products.

## Layers

1. **Governance** — contribution, security, licensing, provenance, and release rules.
2. **Skill content** — task-focused `SKILL.md` files and optional supporting references.
3. **Contracts** — JSON schemas for metadata and future machine-readable catalogs.
4. **Automation** — GitHub Actions for structural and metadata validation.
5. **Evidence** — review notes, test scenarios, source records, and change history.

## Skill lifecycle

`proposed -> draft -> reviewed -> validated -> stable -> deprecated`

A status change must be supported by review evidence. CI validation checks structure and metadata only; domain correctness requires human review and task-based testing.

## Domain boundaries

Cross-cutting skills (architecture, testing, security, Git) should remain independent of any one SJ product. Domain skills (automotive, factory inventory, building management) may reference cross-cutting skills and must state their applicability limits.

## Source and license management

External material must not be copied until its license and attribution requirements are understood. Prefer original summaries and links. Record source title, canonical URL, publisher/author, retrieval date, version/date, license, and the specific claims supported.
