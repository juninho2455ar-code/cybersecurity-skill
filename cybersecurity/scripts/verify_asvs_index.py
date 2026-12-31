#!/usr/bin/env python3
"""Local consistency of published ASVS 5.0.0 ID metadata and partial crosswalk."""
import csv,re,json,sys
from pathlib import Path
if __package__:
    from .review_gate import load_record
else:
    from review_gate import load_record
ROOT=Path(__file__).resolve().parents[1]
PATTERN=re.compile(r"^\| (v5\.0\.0-\d+\.\d+\.\d+) \| ([123]) \|",re.M)
ID=re.compile(r"v5\.0\.0-\d+\.\d+\.\d+\Z")

def verify(index,crosswalk,ledger,expected_count=345):
    issues=[]
    if not isinstance(index,list) or not isinstance(ledger,list) or not isinstance(crosswalk,str):
        return {"status":"failed","issues":["invalid input"]}
    ids={}
    for row in index:
        if (not isinstance(row,dict) or not isinstance(row.get("id"),str) or not ID.fullmatch(row["id"])
                or row.get("level") not in ("1","2","3") or not all(isinstance(row.get(k),str) for k in ("chapter","section"))):
            issues.append("invalid ID metadata");continue
        if row["id"] in ids:issues.append("duplicate metadata ID")
        ids[row["id"]]=row
    if len(index)!=expected_count or len(ids)!=expected_count:issues.append("metadata count mismatch")
    selected=PATTERN.findall(crosswalk)
    mapping=dict(selected)
    if len(selected)!=len(mapping):issues.append("duplicate crosswalk ID")
    if any(k not in ids or ids[k]["level"]!=v for k,v in mapping.items()):issues.append("crosswalk ID or level mismatch")
    byid={}
    for row in ledger:
        if not isinstance(row,dict) or not isinstance(row.get("id"),str) or row["id"] in byid:
            issues.append("invalid ledger row");continue
        byid[row["id"]]=row
    if set(byid)!=set(ids):issues.append("ledger ID coverage mismatch")
    for k,r in byid.items():
        if k not in ids:continue
        if any(r.get(x)!=ids[k][x] for x in ("level","chapter","section")):
            issues.append("ledger metadata mismatch")
        expected="selected_partial_crosswalk" if k in mapping else "not_mapped"
        if r.get("cybersecurity_reference_status")!=expected or r.get("project_status")!="not_project_tested":
            issues.append("false mapping/project status")
    return {"status":"failed" if issues else "ok","issues":issues,
            "ids":len(ids),"mapped":len(mapping),"not_mapped":len(ids)-len(mapping),
            "limitation":"Local consistency of ID metadata and selective mapping; no requirement compliance or source authenticity attested."}
def main():
    try:
        idx=load_record(ROOT/"references/asvs-5.0.0-id-index.json")
        text=(ROOT/"references/asvs-crosswalk.md").read_text()
        with (ROOT/"references/asvs-scope-ledger.csv").open() as f:ledger=list(csv.DictReader(f))
        result=verify(idx,text,ledger)
    except (OSError,ValueError,TypeError,UnicodeError):
        print('{"status":"failed","issues":["local metadata unavailable"]}');return 2
    print(json.dumps(result,ensure_ascii=False));return int(result["status"]!="ok")
if __name__=="__main__":sys.exit(main())
