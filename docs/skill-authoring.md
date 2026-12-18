# Skill Authoring Guide

## Required frontmatter

```yaml
---
name: unique-kebab-case-id
description: Use when the task requires a specific, clearly bounded capability.
version: 1.0.0
status: draft
---
```

Allowed statuses: `draft`, `reviewed`, `validated`, `stable`, `deprecated`.

## Recommended document sections

1. Purpose
2. When to use
3. When not to use
4. Required inputs and context
5. Assumptions and constraints
6. Procedure
7. Expected deliverables
8. Validation and acceptance criteria
9. Failure modes and recovery
10. Safety, privacy, and security
11. Sources and provenance

## Writing rules

- Use imperative, unambiguous instructions.
- Separate facts, assumptions, and recommendations.
- Do not invent APIs, tools, data, benchmark results, or successful execution.
- Include exact commands only when they are safe and contextually correct.
- Prefer official documentation and primary sources.
- State version and platform assumptions.
- Explain how to verify outputs, not merely how to produce them.
- Avoid embedding large copied passages from third-party sources.

## Supporting files

A skill may include `references/`, `examples/`, or `scripts/`. Scripts must be reviewed, have a clear purpose, and never contain secrets. Keep the primary skill concise and link to supporting material.
