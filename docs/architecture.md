# Library Architecture

- Skill packages contain focused instructions with explicit use conditions, workflow, deliverables, validation, failure modes, and safety.
- The source registry records provenance for official documentation, standards, and security guidance.
- The deterministic router returns primary/supporting/excluded skills, matched terms, and clarification states.
- Quality tests cover metadata, source registry integrity, routing behavior, domain separation, and ambiguity.
- CI runs structural validation, Python tests, routing acceptance checks, and basic secret-pattern scanning.

## Routing boundary
The router does not grant tool permissions, inspect a target application's full codebase, or prove skill applicability. An agent must read the chosen skill and confirm task context before action. Ambiguous or conflicting domain tasks should be clarified.

## Security boundary
The scripts use Python's standard library only. The new quality/security workflow pins checkout and setup-python actions to full commit SHAs. The older validation workflow still needs migration to the same policy.

## Evolution
Skills remain draft until reviewed against source material and real project cases. Promotion requires peer review, evaluation evidence, and a named maintenance owner. Passing automated checks is necessary but insufficient.
