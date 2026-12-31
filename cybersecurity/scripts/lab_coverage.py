#!/usr/bin/env python3
"""Generate complete control-to-lab reference matrix; verifies methods exist via AST.
Never claims project coverage or actual runtime pass. No arbitrary code execution.
"""
import ast,csv,json,sys
from pathlib import Path
if __package__:
    from .review_gate import load_record
else:
    from review_gate import load_record
ROOT=Path(__file__).resolve().parents[1]

def test_ids(root):
    root=Path(root).resolve()
    folder=root/"tests"
    if not folder.is_dir() or folder.is_symlink():raise ValueError("invalid tests directory")
    found=set()
    for p in sorted(folder.glob("test_*.py")):
        if p.is_symlink() or not p.is_file() or p.stat().st_size>2*1024*1024:raise ValueError("invalid test artifact")
        p.resolve().relative_to(root)
        for cls in ast.parse(p.read_text()).body:
            if isinstance(cls,ast.ClassDef):
                for fn in cls.body:
                    if isinstance(fn,ast.FunctionDef) and fn.name.startswith("test_"):
                        found.add(f"{p.stem}.{cls.name}.{fn.name}")
    return found

def build_rows(catalog,mapping,known_tests):
    if not isinstance(catalog,list) or not catalog or not isinstance(mapping,dict) or not isinstance(known_tests,set):
        raise ValueError("invalid coverage data")
    if not all(isinstance(x,dict) and isinstance(x.get("control_id"),str) and x["control_id"] and isinstance(x.get("reference"),str) for x in catalog):
        raise ValueError("invalid catalog row")
    ids=[x["control_id"] for x in catalog]
    if len(ids)!=len(set(ids)) or not set(mapping)<=set(ids):raise ValueError("invalid coverage control")
    for refs in mapping.values():
        if not isinstance(refs,list) or not refs or not all(isinstance(x,str) and x in known_tests for x in refs) or len(refs)!=len(set(refs)):
            raise ValueError("unknown test reference")
    return [{"control_id":x["control_id"],"policy_ref":x["reference"],
             "lab_reference_status":"partial_local_reference" if x["control_id"] in mapping else "requires_project_evidence",
             "test_ids":";".join(mapping.get(x["control_id"],[])),
             "project_status":"not_project_tested",
             "limitation":"Lab addresses part of the rule, not full requirement" if x["control_id"] in mapping else "No dedicated executable lab reference asserted"}
            for x in catalog]
def main():
    try:
        with (ROOT/"references/control-catalog.csv").open() as f:catalog=list(csv.DictReader(f))
        mapping=load_record(ROOT/"references/lab-coverage-map.json")
        rows=build_rows(catalog,mapping,test_ids(ROOT))
    except (ValueError,OSError,SyntaxError,KeyError,TypeError):
        print("Coverage references invalid.",file=sys.stderr);return 2
    writer=csv.DictWriter(sys.stdout,fieldnames=rows[0].keys(),lineterminator="\n")
    writer.writeheader();writer.writerows(rows)
    return 0
if __name__=="__main__":sys.exit(main())
