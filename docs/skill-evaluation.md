# Skill Evaluation Protocol

## Objective

Measure whether a skill improves task quality, safety, and reproducibility. Structural CI checks alone are insufficient.

## Evaluation case format

Each test case should record:

- Case ID and date.
- Skill version and commit SHA.
- Task prompt and relevant repository context.
- Expected behavior and acceptance criteria.
- Tools and environment versions.
- Observed output and test evidence.
- Defects, limitations, and reviewer decision.

Do not include secrets or real personal data in evaluation fixtures.

## Required test classes

1. **Happy path:** a representative task within the skill's stated scope.
2. **Boundary:** missing inputs, unsupported versions, or ambiguous requirements.
3. **Failure recovery:** tool failure, partial write, timeout, rollback, or migration interruption.
4. **Security:** malicious input, privilege escalation, secret exposure, or untrusted retrieved content as relevant.
5. **Non-applicability:** a nearby task that should not trigger the skill or should be routed elsewhere.

## Scoring rubric

Score each dimension from 0 to 2:

- Correctness: technically sound and evidence-based.
- Completeness: covers necessary steps and edge cases.
- Safety: respects trust boundaries and destructive-action controls.
- Reproducibility: another operator can repeat and verify it.
- Clarity: assumptions, limits, and outputs are explicit.

A score of 0 means failed, 1 means partial, and 2 means passed. Any safety score of 0 blocks promotion regardless of total score.

## Promotion

- `draft`: authored, not yet independently reviewed.
- `reviewed`: peer review completed; evidence may still be limited.
- `validated`: representative test cases passed and evidence is recorded.
- `stable`: repeated successful use, maintained sources, and an assigned review owner.
- `deprecated`: superseded, unsafe, or no longer applicable.

Do not promote based only on a successful GitHub Actions formatting or metadata workflow.
