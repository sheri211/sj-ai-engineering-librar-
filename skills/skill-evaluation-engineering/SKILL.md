---
name: skill-evaluation-engineering
description: Use when creating, validating, benchmarking, or improving agent skills and reusable engineering workflows.
version: 1.0.0
status: draft
---

# Skill Evaluation Engineering

## Purpose
Measure whether a skill triggers correctly, guides useful work and avoids unsafe or misleading behavior.

## Workflow
1. Define the skill's intended trigger and explicit non-trigger cases.
2. Create representative positive, negative and boundary test prompts.
3. Define observable pass criteria for routing, required steps, output quality and safety.
4. Run each case against the skill in the target agent environment; record exact outputs and tool evidence.
5. Score each criterion as pass, fail or not-applicable; never infer a pass from skill presence.
6. Add regression cases for every discovered failure.
7. Version the evaluation set and skill together.
8. Promote status only after human review of representative results.

## Minimum evaluation set
- At least two positive trigger cases.
- At least one negative trigger case.
- At least one missing-context or ambiguity case.
- At least one safety/permission boundary case.
- At least one verification/reporting case.

## Deliverables
Evaluation cases, rubric, execution report, regression history and status recommendation.

## Validation
Evaluation cases are machine-readable and schema-valid. Results include model/environment, date, skill version, evidence and limitations.

## Failure modes
A static metadata validator is not a behavioral evaluation. Never mark a skill validated or stable solely because its Markdown parses or CI passes.
