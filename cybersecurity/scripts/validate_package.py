#!/usr/bin/env python3
"""Check the portable cybersecurity package layout and local Markdown links, read-only."""
import argparse
import json
from pathlib import Path
import re
import sys
from urllib.parse import unquote, urlsplit

REQUIRED = {
    "SKILL.md", "README.md", "agents/principal.md", "agents/identity-sessions.md",
    "agents/authorization-isolation.md", "agents/api-inputs-files.md", "agents/payments.md",
    "agents/infrastructure.md", "agents/dependencies-ci.md", "agents/incident-monitoring.md",
    "agents/defensive-engineer.md", "agents/independent-reviewer.md", "policies/application.md",
    "policies/identity.md", "policies/authorization.md", "policies/payments.md", "policies/server.md",
    "policies/secrets.md", "policies/supply-chain.md", "policies/observability.md", "policies/resilience.md",
    "checklists/release.md", "references/sources.md", "references/review-gates.md",
    "scripts/check_config.py", "scripts/check_scope.py", "scripts/review_gate.py",
    "scripts/validate_package.py", "tests/test_review_gate.py", "examples/ledger.py",
    "examples/identity_access.py", "examples/safe_upload.py", "examples/audit_events.py",
    "templates/scope.json", "templates/inventory.json", "templates/coverage.csv",
    "templates/exceptions.csv", "templates/report.md", "runbooks/incident-plan.md",
    "checkpoints/01-architecture.md",
    "references/asvs-crosswalk.md", "references/incident-exercises.md",
    "references/comparative-evaluation.md", "references/enterprise-barriers.md",
    "scripts/verify_all.py", "scripts/verify_manifest.py", "scripts/select_controls.py",
    "scripts/summarize_scan.py", "scripts/check_inventory.py",
    "examples/web-handler.mjs", "examples/fastapi_boundary.py",
    "optional_tests/test_fastapi_boundary.py", "examples/pilot/README.md"
}
DIRECTORIES = {"agents", "policies", "checklists", "references", "scripts", "examples", "tests", "templates", "runbooks", "checkpoints"}
LINK = re.compile(r"(?<!!)\[[^\]\n]+\]\(([^)\n]+)\)")
MAX_FILE_BYTES = 2 * 1024 * 1024

def validate(root, required=REQUIRED, directories=DIRECTORIES):
    root = Path(root).resolve()
    issues, links, files = [], 0, 0
    if not root.is_dir():
        return {"status": "failed", "issues": ["pasta ausente"], "files": 0, "internal_links": 0}
    def safe_path(path):
        try:
            path.resolve().relative_to(root)
            return True
        except (OSError, ValueError, RuntimeError):
            return False
    for directory in sorted(directories):
        p = root / directory
        if not p.is_dir() or p.is_symlink():
            issues.append(f"pasta obrigatória inválida: {directory}")
    for name in sorted(required):
        p = root / name
        if not p.is_file() or p.is_symlink() or not safe_path(p):
            issues.append(f"arquivo obrigatório inválido: {name}")
    for p in sorted(root.rglob("*")):
        rel = p.relative_to(root).as_posix()
        if "__pycache__" in p.parts or p.suffix == ".pyc":
            continue
        if p.is_symlink() or not safe_path(p):
            issues.append(f"link simbólico ou caminho externo: {rel}")
            continue
        if p.is_dir():
            continue
        if not p.is_file():
            issues.append(f"objeto não regular: {rel}")
            continue
        files += 1
        if p.stat().st_size == 0 or p.stat().st_size > MAX_FILE_BYTES:
            issues.append(f"tamanho inesperado: {rel}")
            continue
        if p.suffix.lower() != ".md":
            continue
        try:
            content = p.read_text(encoding="utf-8")
        except (OSError, UnicodeError):
            issues.append(f"Markdown ilegível: {rel}")
            continue
        # Ignore fenced code examples (commands/link syntax are not navigation).
        content = re.sub(r"(?ms)^\s*```.*?^\s*```[^\n]*", "", content)
        for raw in LINK.findall(content):
            target = raw.strip()
            if target.startswith("<") and target.endswith(">"):
                target = target[1:-1]
            if target.startswith("#"):
                continue
            try:
                url = urlsplit(target)
            except ValueError:
                issues.append(f"link inválido: {rel}")
                continue
            if url.scheme in ("https", "http", "mailto"):
                continue  # network is never accessed
            if url.scheme or url.netloc or target.startswith("/"):
                issues.append(f"link não portável: {rel}")
                continue
            path = p.parent / unquote(url.path)
            links += 1
            if not safe_path(path) or not path.exists() or path.is_symlink():
                issues.append(f"link interno ausente/inválido em {rel}: {target}")
    return {"status": "ok" if not issues else "failed", "issues": issues,
            "files": files, "internal_links": links,
            "limitation": "Layout e links Markdown inline sem título; não processa todas as variantes Markdown nem confere conteúdo externo, semântica ou segredos."}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=str(Path(__file__).resolve().parents[1]))
    args = parser.parse_args()
    result = validate(args.root)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["status"] == "ok" else 1

if __name__ == "__main__":
    sys.exit(main())
