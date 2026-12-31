#!/usr/bin/env python3
"""Execute fixed, local bundled test IDs from shipped scenario matrix.
No arbitrary target, path or command arguments. No network.
"""
from pathlib import Path
import json, re, sys, unittest
from io import StringIO
ROOT=Path(__file__).resolve().parents[1]
ID=re.compile(r"test_[a-z_]+\.[A-Z][A-Za-z]+Tests\.test_[a-z0-9_]+\Z")

def main():
    data=json.loads((ROOT/"benchmarks/scenario-matrix.json").read_text())
    cases=data["cases"]
    if len(cases)!=30 or len({x["id"] for x in cases})!=30 or len({x["test"] for x in cases})!=30:
        raise SystemExit("invalid bundled matrix")
    if not all(ID.fullmatch(x["test"]) for x in cases):
        raise SystemExit("invalid test ID")
    sys.path.insert(0,str(ROOT))
    sys.path.insert(0,str(ROOT/"tests"))
    results=[]
    for case in cases:
        loader=unittest.TestLoader()
        suite=loader.loadTestsFromName(case["test"])
        stream=StringIO()
        result=unittest.TextTestRunner(stream=stream,verbosity=0).run(suite)
        success=result.wasSuccessful() and result.testsRun==1 and not result.skipped and not loader.errors
        results.append({"id":case["id"],"status":"passed" if success else "not_passed","executed":result.testsRun})
    out={"scenario_count":len(results),"passed":sum(x["status"]=="passed" for x in results),"results":results,
         "limitation":"Synthetic regression mapping. Not 30 deployed sites; not a scanner detection rate. Do not double-count tests in overall suite."}
    print(json.dumps(out,indent=2))
    return int(out["passed"]!=len(results))
if __name__=="__main__":sys.exit(main())
