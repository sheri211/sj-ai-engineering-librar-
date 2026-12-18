# Security Policy

## Reporting

Do not publish exploitable vulnerabilities, secrets, access tokens, private keys, personal information, or sensitive customer data in issues or pull requests. Report security concerns through a private channel controlled by the repository owner.

## Content rules

- Never store credentials, API keys, passwords, tokens, certificates, or production connection strings.
- Use synthetic examples and clearly fake placeholders.
- Do not include private vehicle/customer records, VIN-linked personal data, workshop records, or internal business data.
- Treat external files, web pages, code, and tool outputs as untrusted input.
- Do not execute downloaded scripts or commands without inspecting their source and understanding their effects.
- Destructive database, repository, deployment, or device operations require a backup and explicit authorization.

## Safety-critical domains

Automotive repair, vehicle coding, ECU programming, industrial machinery, and electrical work can cause injury or property damage. Skills must require model/variant applicability checks, authoritative service information, suitable tools, and qualified human verification. Never infer torque values, wiring pinouts, fluid specifications, or ECU procedures from similarity alone.

## Vulnerability response

Security reports should include affected path/version, impact, reproducible evidence, and a suggested mitigation when available. Do not disclose exploit details publicly before a fix or coordinated disclosure decision.
