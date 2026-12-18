from __future__ import annotations

import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
SECRET_PATTERNS = {
    "private key block": re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
    "AWS access key": re.compile(r"\\bAKIA[0-9A-Z]{16}\\b"),
    "GitHub token": re.compile(r"\\bgh[pousr]_[A-Za-z0-9]{30,}\\b"),
    "generic credential assignment": re.compile(r"""(?i)\\b(password|secret|api[_-]?key|access[_-]?token)\\s*[:=]\\s*['"][^'"]{12,}['"]"""),
}
ACTION_PATTERN = re.compile(r"^\\s*uses:\\s*([^@\\s]+)@([^\\s#]+)", re.M)
SHA_PATTERN = re.compile(r"^[0-9a-f]{40}$")

def tracked_files() -> list[pathlib.Path]:
    try:
        output = subprocess.check_output(["git", "ls-files", "-z"], cwd=ROOT)
        return [ROOT / item.decode("utf-8") for item in output.split(b"\\0") if item]
    except (FileNotFoundError, subprocess.CalledProcessError):
        return [path for path in ROOT.rglob("*") if path.is_file()]

def main() -> int:
    findings = []
    for path in tracked_files():
        if not path.is_file() or path.name == "security_scan.py":
            continue
        if any(part in {".git", "__pycache__", "node_modules", ".venv"} for part in path.parts):
            continue
        try:
            content = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue

        for label, pattern in SECRET_PATTERNS.items():
            for match in pattern.finditer(content):
                line = content.count("\\n", 0, match.start()) + 1
                findings.append(f"{path.relative_to(ROOT).as_posix()}:{line}: possible {label}")

        if path.parent == ROOT / ".github" / "workflows":
            for match in ACTION_PATTERN.finditer(content):
                action, reference = match.groups()
                if action.startswith("./"):
                    continue
                if not SHA_PATTERN.fullmatch(reference):
                    line = content.count("\\n", 0, match.start()) + 1
                    findings.append(f"{path.relative_to(ROOT).as_posix()}:{line}: action {action} is not pinned to a full 40-character commit SHA")

    if findings:
        print("Security guardrail findings (manual review required):")
        print("\\n".join(findings))
        return 1
    print("No configured secret patterns found; all external workflow actions are SHA-pinned.")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
