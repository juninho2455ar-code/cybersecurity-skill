#!/usr/bin/env python3
"""Emit a read-only CSV control index from the shipped Markdown policy tables/headings."""
import argparse
import csv
from pathlib import Path
import re
import sys

CONTROL = re.compile(r"^([A-Z][A-Z0-9]+-\d{2})\b")
HEADING = re.compile(r"^#{1,6}\s+([A-Z][A-Z0-9]+-\d{2})\s+(?:—\s*)?(.*?)\s*$")

def build(root):
    root = Path(root).resolve()
    result = {}
    for dirname in ("policies", "runbooks", "checklists"):
        folder = root / dirname
        if not folder.is_dir() or folder.is_symlink():
            raise ValueError("pasta inválida")
    paths = [*root.glob("policies/*.md"), *root.glob("runbooks/*.md"), root / "checklists/web-release.md"]
    for path in sorted(paths):
        if not path.exists() and path.name == "web-release.md":
            continue
        try:
            path.resolve().relative_to(root)
        except (ValueError, OSError, RuntimeError):
            raise ValueError("documento fora da pasta") from None
        if path.is_symlink() or not path.is_file() or path.stat().st_size > 2*1024*1024:
            raise ValueError("documento inválido")
        text = path.read_text(encoding="utf-8")
        for number, line in enumerate(text.splitlines(), 1):
            if line.startswith("|"):
                cols = [x.strip() for x in line.strip("|").split("|")]
                if not cols:
                    continue
                match = CONTROL.match(cols[0])
                if not match:
                    continue
                identifier = match.group(1)
                rule = cols[0][len(identifier):].strip() or (cols[1] if len(cols)>1 else "")
            else:
                match = HEADING.match(line)
                if not match:
                    continue
                identifier, rule = match.groups()
            # Do not index mere reference tables in runbooks other than title headings.
            if path.parent.name == "runbooks" and not line.startswith("# "):
                continue
            if identifier in result:
                raise ValueError("identificador duplicado")
            result[identifier] = {"control_id":identifier, "rule_summary":rule,
                                  "reference":f"{path.relative_to(root).as_posix()}:{number}",
                                  "applicability":"to_assess", "evidence_status":"not_project_tested"}
    return [result[i] for i in sorted(result)]

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root", default=str(Path(__file__).resolve().parents[1]))
    args = p.parse_args()
    try:
        records = build(args.root)
        if not records:
            raise ValueError("catálogo vazio")
    except (OSError, ValueError, UnicodeError):
        print("Catálogo inválido ou indisponível.", file=sys.stderr)
        return 2
    writer = csv.DictWriter(sys.stdout, fieldnames=["control_id","rule_summary","reference","applicability","evidence_status"], lineterminator="\n")
    writer.writeheader()
    writer.writerows(records)
    return 0

if __name__ == "__main__":
    sys.exit(main())
