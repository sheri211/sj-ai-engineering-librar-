# Skill Library Tests

Run with Python 3.10+ and the standard library only:

```powershell
python scripts/validate_skills.py
python -m unittest discover -s tests -v
python scripts/security_scan.py
python scripts/route_skills.py --task "Design a PostgreSQL schema for SJ Building tenant billing" --json
```

The tests cover skill metadata, source registry integrity, deterministic routing, domain separation, ambiguity, and immutable GitHub Action references. They do not prove an application built with a skill is correct; each real project still needs functional, integration, security, and acceptance tests.
