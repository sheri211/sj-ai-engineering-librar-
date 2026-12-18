# Skill Evaluation Cases

These are executable acceptance scenarios for skill-routing and skill-content quality. They use synthetic prompts and contain no customer data.

| ID | Input task | Expected primary skill | Must not select | Acceptance evidence |
|---|---|---|---|---|
| R-01 | Build a React form with async validation | react-engineering | sj-factory-inventory-domain | React skill selected; API validation mentioned |
| N-01 | Harden a Node.js upload endpoint | nodejs-engineering | sj-building-domain | Body limits, auth, safe file handling, tests |
| P-01 | Design tenant-isolated PostgreSQL schema | postgresql-engineering | sj-maintenance-domain | Constraints, RLS caveats, concurrency tests |
| A-01 | Compare modular monolith and microservices | software-architecture | react-engineering | Quality attributes and ADR alternatives |
| D-01 | Secure GitHub Actions release workflow | devops-supply-chain | sj-building-domain | Least privilege, immutable action refs, provenance |
| M-01 | Parse OBD-II DTC and document adapter limits | sj-maintenance-domain | sj-factory-inventory-domain | Vehicle/ECU coverage and no false support claim |
| B-01 | Calculate recurring building service charges | sj-building-domain | sj-factory-inventory-domain | Versioned formula, auditable ledger, currency |
| F-01 | Transfer raw material between warehouses | sj-factory-inventory-domain | sj-building-domain | Paired movements, in-transit state, conservation |
| X-01 | "Make it better" with no product or code context | clarification | all domain skills | Router refuses confident selection |
| X-02 | Tune PostgreSQL indexes for a building invoice report | postgresql-engineering | sj-maintenance-domain | DB primary; building domain only if business semantics matter |

## Evaluation protocol

1. Run `python -m unittest discover -s tests -v`.
2. Run each routing case through `python scripts/route_skills.py --task "..." --json`.
3. Compare the selected primary and exclusions to the table.
4. A wrong domain selection, missing clarification, or high-risk task without escalation is a failure.
5. Review the selected skill content against its acceptance evidence; routing accuracy alone does not validate implementation quality.
