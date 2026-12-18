from __future__ import annotations
import pathlib, re, subprocess, sys
ROOT=pathlib.Path(__file__).resolve().parents[1]
PATTERNS={
 "private key block":re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
 "AWS access key":re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
 "GitHub token":re.compile(r"\bgh[pousr]_[A-Za-z0-9]{30,}\b"),
 "generic credential assignment":re.compile(r"(?i)\b(password|secret|api[_-]?key|access[_-]?token)\s*[:=]\s*['\"][^'\"]{12,}['\"]"),
}
def files():
 try:
  out=subprocess.check_output(["git","ls-files","-z"],cwd=ROOT)
  return [ROOT/x.decode("utf-8") for x in out.split(b"\0") if x]
 except (FileNotFoundError,subprocess.CalledProcessError):
  return [p for p in ROOT.rglob("*") if p.is_file()]
def main():
 findings=[]
 for path in files():
  if not path.is_file() or path.name=="security_scan.py" or any(x in {".git","__pycache__","node_modules",".venv"} for x in path.parts): continue
  try: content=path.read_text(encoding="utf-8")
  except (UnicodeDecodeError,OSError): continue
  for label,pattern in PATTERNS.items():
   for match in pattern.finditer(content):
    findings.append(f"{path.relative_to(ROOT).as_posix()}:{content.count(chr(10),0,match.start())+1}: possible {label}")
 if findings:
  print("Potential secret patterns found (manual review required):"); print("\n".join(findings)); return 1
 print("No configured secret patterns found in scanned files."); return 0
if __name__=="__main__": raise SystemExit(main())
