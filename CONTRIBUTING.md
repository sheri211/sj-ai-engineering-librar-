# Contributing

## Before changing content

1. Identify the intended users and task boundary.
2. Check whether an existing skill should be improved rather than duplicated.
3. Verify external references and their licenses.
4. Keep secrets, credentials, customer data, and proprietary material out of commits.
5. Mark unverified claims and draft skills clearly.

## Skill contributions

Every new skill must:
- Have a unique kebab-case directory and matching frontmatter `name`.
- Explain when it should and should not be used.
- Define inputs, assumptions, outputs, and a repeatable workflow.
- Include validation steps and expected evidence.
- Document common failure modes and safe recovery.
- Include source attribution for non-original material.
- Avoid claiming tool access or execution that the agent does not actually have.

## Review checklist

- [ ] Scope is narrow and non-duplicative.
- [ ] Instructions are actionable and internally consistent.
- [ ] Commands are safe, platform-specific where needed, and explained.
- [ ] Destructive actions require explicit confirmation.
- [ ] Security and privacy implications are covered.
- [ ] Sources, versions, and licenses are recorded.
- [ ] Examples are clearly marked and do not contain real secrets.
- [ ] Validation workflow passes.

## Change management

Use focused commits with descriptive messages. Prefer draft status until a skill has been exercised on representative tasks and reviewed. Breaking changes to schemas or shared conventions must update the documentation and tests in the same change.
