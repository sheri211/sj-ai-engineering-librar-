# Skill Library Tests

Run with Python 3.10+ and the standard library only:

```powershell
python -m unittest discover -s tests -v
python scripts/validate_skills.py
python scripts/security_scan.py
python scripts/route_skills.py --task "Design a PostgreSQL schema for SJ Building tenant billing" --json
```

These tests verify structural quality, source registry integrity, deterministic routing, domain separation, and clarification behavior. They do not prove an application built with a skill is correct; each real project still needs functional, integration, security, and acceptance tests.
