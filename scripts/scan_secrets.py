#!/usr/bin/env python3
"""Scan a project for hard-coded secrets (API keys, tokens, private keys).

Usage: python3 -I scan_secrets.py <project_dir> [--json]
Exit code 1 if any HIGH finding, else 0. Values are masked in the output.
Standard library only.
"""
import json
import os
import re
import sys

SKIP_DIRS = {".git", "node_modules", "vendor", ".svn", "__pycache__", ".idea", ".vscode"}
TEXT_EXT = {
    ".php", ".js", ".mjs", ".cjs", ".ts", ".tsx", ".jsx", ".vue", ".svelte", ".html", ".htm",
    ".css", ".scss", ".json", ".yml", ".yaml", ".xml", ".ini", ".conf", ".env", ".txt", ".md",
    ".py", ".rb", ".sh", ".twig", ".tpl", ".sql", ".toml", ".properties",
}
CLIENT_EXT = {".js", ".mjs", ".cjs", ".ts", ".tsx", ".jsx", ".vue", ".svelte", ".html", ".htm", ".css", ".json"}
PLACEHOLDER = re.compile(r"(your|example|placeholder|xxx+|changeme|dummy|test_?key|<|\*\*\*|here|\.\.\.|%s|\{\{)", re.I)

PATTERNS = [
    ("OpenAI key", re.compile(r"\bsk-(?:proj-|svcacct-|admin-)?[A-Za-z0-9_-]{20,}")),
    ("Anthropic key", re.compile(r"\bsk-ant-[A-Za-z0-9_-]{20,}")),
    ("Google API key", re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b")),
    ("AWS access key", re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b")),
    ("GitHub token", re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{36}\b|\bgithub_pat_[A-Za-z0-9_]{60,}")),
    ("Stripe live key", re.compile(r"\b(?:sk|rk)_live_[A-Za-z0-9]{20,}")),
    ("Slack token", re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}")),
    ("Telegram bot token", re.compile(r"\b\d{8,10}:AA[A-Za-z0-9_-]{33}\b")),
    ("Private key block", re.compile(r"-----BEGIN (?:RSA |EC |DSA |OPENSSH |PGP )?PRIVATE KEY")),
    ("JWT", re.compile(r"\beyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}")),
    ("Generic secret assignment", re.compile(
        r"""(?i)(?:api[_-]?key|apikey|secret|access[_-]?token|auth[_-]?token|client[_-]?secret|password|passwd|pwd)"""
        r"""['"]?\s*(?:=>|=|:)\s*['"]([^'"\s]{12,})['"]""")),
]


def mask(value: str) -> str:
    value = value.strip()
    if len(value) <= 8:
        return "****"
    return value[:4] + "…" + value[-4:]


def iter_files(root):
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for name in filenames:
            path = os.path.join(dirpath, name)
            ext = os.path.splitext(name)[1].lower()
            if ext in TEXT_EXT or name.startswith(".env") or name in {"wp-config.php", "auth.json"}:
                yield path


def scan(root):
    findings = []
    for path in iter_files(root):
        try:
            if os.path.getsize(path) > 5 * 1024 * 1024:
                continue
            with open(path, "r", encoding="utf-8", errors="ignore") as fh:
                lines = fh.readlines()
        except OSError:
            continue
        rel = os.path.relpath(path, root)
        ext = os.path.splitext(path)[1].lower()
        client = ext in CLIENT_EXT
        for lineno, line in enumerate(lines, 1):
            seen = set()
            for label, rx in PATTERNS:
                for m in rx.finditer(line):
                    value = m.group(1) if m.groups() else m.group(0)
                    if PLACEHOLDER.search(value) or PLACEHOLDER.search(m.group(0)):
                        continue
                    if label == "Generic secret assignment" and re.search(r"[$(]|get_option|getenv|env\(|constant\(", value):
                        continue
                    if value in seen or any(value in v or v in value for v in seen):
                        continue
                    seen.add(value)
                    severity = "HIGH"
                    if label == "Generic secret assignment" and not client:
                        severity = "MEDIUM"
                    note = "shipped to browser — anyone can read it" if client else "hard-coded in source"
                    findings.append({
                        "severity": severity, "type": label, "file": rel, "line": lineno,
                        "value": mask(value), "note": note,
                    })

    # .env / gitignore hygiene
    has_env = any(n.startswith(".env") and n != ".env.example" for n in os.listdir(root))
    gi = os.path.join(root, ".gitignore")
    gi_text = open(gi, encoding="utf-8", errors="ignore").read() if os.path.exists(gi) else ""
    if has_env and ".env" not in gi_text:
        findings.append({"severity": "HIGH", "type": ".env not git-ignored", "file": ".gitignore", "line": 0,
                         "value": "", "note": "add .env and .env.* to .gitignore"})
    if os.path.isdir(os.path.join(root, ".git")) and not os.path.exists(gi):
        findings.append({"severity": "MEDIUM", "type": "No .gitignore", "file": ".", "line": 0,
                         "value": "", "note": "create one (.env, *.log, node_modules, *.pem, *.key)"})
    return findings


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args or not os.path.isdir(args[0]):
        print(__doc__)
        sys.exit(2)
    findings = scan(args[0])
    if "--json" in sys.argv:
        print(json.dumps(findings, ensure_ascii=False, indent=2))
    else:
        if not findings:
            print("scan_secrets: 0 findings ✔")
        else:
            print(f"scan_secrets: {len(findings)} finding(s)\n")
            for f in sorted(findings, key=lambda x: (x["severity"] != "HIGH", x["file"], x["line"])):
                loc = f"{f['file']}:{f['line']}" if f["line"] else f["file"]
                print(f"[{f['severity']}] {f['type']:<26} {loc}  {f['value']}  — {f['note']}")
            print("\nFix: move secrets to environment variables / wp-config.php constants, call APIs server-side,"
                  " and ROTATE any key that was ever committed or published.")
    sys.exit(1 if any(f["severity"] == "HIGH" for f in findings) else 0)


if __name__ == "__main__":
    main()
