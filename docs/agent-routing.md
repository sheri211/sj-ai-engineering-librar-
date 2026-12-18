# Agent Skill Routing

The routing script is a conservative deterministic helper, not an LLM classifier or permission system.

## Run locally
```powershell
python scripts/route_skills.py --task "Design a PostgreSQL schema for SJ Building tenant billing" --json
```
Exit code 0 means a candidate set was returned. Exit code 2 means clarification is required.

## Policy
1. Parse requested outcome, platform, framework, and business domain.
2. Run the router and inspect primary, supporting, excluded skills, and matched terms.
3. Read the primary skill and only supporting skills that materially affect the task.
4. Check the actual repository, versions, architecture, and user constraints before applying instructions.
5. If the task is vague or contains conflicting SJ business domains, ask one focused clarification question.
6. Skills do not authorize tools, external actions, production writes, payments, vehicle actuation, or destructive operations.

## Limitation
Keyword routing can miss synonyms or select an incomplete candidate. Use it as a shortlist with human/agent review. Scores are not calibrated probabilities.
