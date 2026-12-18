# Runtime execution contract

## Scope
The runtime planner converts a task context into a reviewable plan. It does **not** call an LLM, execute shell commands, access repositories, install dependencies, deploy software, or grant permissions.

## Inputs
- Required: a task description with a concrete outcome.
- Optional: a known project ID, verified repository slug, stack, requested actions, and constraints.
- Project registry entries intentionally leave repository and stack unset until verified.

## Planning behavior
1. Route the task using the deterministic skill router.
2. Stop when clarification is required; do not produce an executable plan.
3. Attach only registered project context explicitly named by the caller.
4. Keep the primary skill separate from supporting skills.
5. Produce a permission proposal, not a permission grant.

## Permission model
- Default: `read` only.
- `write`, `network`, `install_dependency`, and `deploy` require explicit approval for that task and scope.
- `destructive` requires a separate, explicit confirmation naming the target and expected impact.
- Approval is not persisted between tasks.
- A requested action outside the allowlist is rejected.
- The planner never executes tools.

## Lifecycle
Skills remain `draft` unless a named human reviewer records evidence and date. `reviewed` and `validated` are workflow states, not claims of universal correctness or safety.

## Verification
Run:
```powershell
python scripts/build_execution_plan.py --task "Create a React form with validation" --json
python scripts/build_execution_plan.py --task "Update SJ Building tenant invoice workflow" --project sj-building --actions read,write --json
python -m unittest discover -s tests -v
```
The second example proposes a write approval; it does not perform a write.
