#!/usr/bin/env python3
"""Check shipped catalog and lab reference matrix against current package source."""
import csv,json,sys
from pathlib import Path
if __package__:
    from .control_catalog import build
    from .lab_coverage import build_rows,test_ids
    from .review_gate import load_record
else:
    from control_catalog import build
    from lab_coverage import build_rows,test_ids
    from review_gate import load_record
ROOT=Path(__file__).resolve().parents[1]
def compare(actual,expected,lab_actual,lab_expected):
    errors=[]
    if actual!=expected:errors.append("control catalog differs from current policy index")
    if lab_actual!=lab_expected:errors.append("lab coverage differs from current mapping")
    if any(r.get("project_status")!="not_project_tested" for r in lab_actual):
        errors.append("project verification claim in lab coverage")
    return errors
def main():
    try:
        actual=build(ROOT)
        with (ROOT/"references/control-catalog.csv").open() as f:expected=list(csv.DictReader(f))
        with (ROOT/"references/lab-coverage.csv").open() as f:lab_expected=list(csv.DictReader(f))
        mapping=load_record(ROOT/"references/lab-coverage-map.json")
        lab_actual=build_rows(expected,mapping,test_ids(ROOT))
        errors=compare(actual,expected,lab_actual,lab_expected)
    except (OSError,ValueError,TypeError,KeyError,SyntaxError):
        errors=["catalog or mapping invalid"]
    print(json.dumps({"status":"ok" if not errors else "failed","issues":errors,
                       "limitation":"Static consistency only, not attestations or test results."}))
    return int(bool(errors))
if __name__=="__main__":sys.exit(main())
