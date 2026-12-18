# Quality Gates

A skill is not production-ready merely because it exists or passes automated formatting checks.

## Gate 1 — Structural

- Valid frontmatter and required fields.
- Unique skill identifier.
- Required sections present.
- No empty or placeholder-only instructions.

## Gate 2 — Technical

- Claims checked against authoritative documentation or reproducible tests.
- Version/platform applicability stated.
- Commands and code examples reviewed.
- Failure and rollback paths documented.

## Gate 3 — Security and safety

- No secrets or personal data.
- Untrusted input boundaries identified.
- Destructive actions require confirmation and backup.
- Safety-critical instructions require authoritative references and human verification.

## Gate 4 — Task validation

- Test on at least one representative task.
- Record expected versus observed result.
- Record limitations and known failure cases.
- Reviewer approves status promotion.

## Gate 5 — Maintenance

- Review links and version-sensitive guidance periodically.
- Mark obsolete skills deprecated rather than silently leaving unsafe instructions active.
- Keep a change history for meaningful behavior changes.

## CI scope

The initial workflow validates metadata and required sections. It does not prove that code examples run, that sources are current, or that a procedure is safe for a particular product or vehicle.
