# Controlled Autonomy Policy

## Default behavior
The agent may independently perform reversible, scoped engineering work: inspect files, research public documentation, draft plans, edit code, run tests, update documentation, create a feature branch, and commit changes within the authorized repository.

## Approval required
Obtain explicit user approval before:
- Public release, app-store submission, production deployment, or public announcement.
- Paid infrastructure, subscriptions, domains, hosted services, or usage that can incur charges.
- Destructive data operations, irreversible migrations, force-pushes, history rewrites, or deletion.
- Repository visibility, permissions, secrets, branch protection, or organization policy changes.
- Accessing or modifying production/customer data.
- Signing with a personal/company identity or distributing signed production binaries.
- Material legal, privacy, safety, or product-scope decisions not already specified.

## Branch and review policy
- Use a focused feature branch for multi-file changes.
- Never silently push implementation directly to the default branch.
- Prefer a pull request with a concise risk summary and test evidence.
- Do not merge unless explicitly authorized.
- If branch or PR tools are unavailable, state the limitation and do not imply a review occurred.

## Evidence policy
Every completion report must separate:
- Passed: command/tool ran and returned a passing result.
- Failed: command/tool ran and returned a failure.
- Blocked: execution was impossible due to access, environment, credentials, or platform constraints.
- Not run: not attempted.
A configured workflow is not a successful workflow run. A generated artifact is not a verified installation. A successful API response is not proof of end-to-end correctness.

## Secrets and credentials
Never ask the user to paste tokens, passwords, private keys, signing certificates, or recovery codes into chat or repository files. Use the platform's secure secret manager and explain the required secret names without requesting their values.
