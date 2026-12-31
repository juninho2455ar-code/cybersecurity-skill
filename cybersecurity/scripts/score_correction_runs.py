#!/usr/bin/env python3
"""Compare observed before/after test outcomes from the same frozen suite.
No execution, deployment, or claim of correctness from metadata alone.
"""
import argparse,json,sys,re
if __package__:
    from .review_gate import load_record,valid_text
else:
    from review_gate import load_record,valid_text
HEX=re.compile(r"[a-f0-9]{64}\Z")
def canonical(value):
    return valid_text(value) and value==value.strip()
def compare(before,after):
    if not isinstance(before,dict) or not isinstance(after,dict):raise ValueError("invalid runs")
    if any(not canonical(r.get("version")) or not canonical(r.get("scope_ref")) or r.get("synthetic_only") is not True for r in (before,after)):
        raise ValueError("scope/version missing")
    if before["scope_ref"]!=after["scope_ref"] or before["version"]==after["version"]:raise ValueError("incompatible runs")
    suite=before.get("suite_sha256")
    if type(suite) is not str or not HEX.fullmatch(suite) or suite!=after.get("suite_sha256"):
        raise ValueError("suite changed or missing")
    def idx(run):
        out={}
        if type(run.get("tests")) is not list:raise ValueError("invalid tests")
        for t in run["tests"]:
            if not isinstance(t,dict) or not canonical(t.get("id")) or t["id"] in out or t.get("status") not in ("pass","fail","error","skip"):
                raise ValueError("invalid outcome")
            out[t["id"]]=t["status"]
        return out
    a=idx(before);b=idx(after)
    if not a or a.keys()!=b.keys():raise ValueError("test inventory mismatch")
    fixed=[];regressions=[];persistent=[];uncertain=[];lost_passes=[]
    for id in a:
        x,y=a[id],b[id]
        if x=="fail" and y=="pass":fixed.append(id)
        elif x=="pass" and y=="fail":regressions.append(id)
        elif x=="fail" and y=="fail":persistent.append(id)
        if x=="pass" and y in ("error","skip"):lost_passes.append(id)
        if x in ("error","skip") or y in ("error","skip"):uncertain.append(id)
    return {"before_version":before["version"],"after_version":after["version"],"scope_ref":before["scope_ref"],"suite_sha256":suite,"total":len(a),"before_pass":sum(x=="pass" for x in a.values()),"after_pass":sum(x=="pass" for x in b.values()),
            "fixed":fixed,"regressions":regressions,"persistent_failures":persistent,"uncertain":uncertain,"lost_passes":lost_passes,
            "status":"no_observed_regression_and_all_pass" if all(x=="pass" for x in b.values()) and not uncertain else "review_required",
            "limitation":"Observed same-suite outcomes only. Does not prove completeness of tests, authorized scope, actual execution or absence of other defects."}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("before");p.add_argument("after");a=p.parse_args()
    try:r=compare(load_record(a.before),load_record(a.after))
    except (ValueError,OSError,TypeError,RecursionError):print('{"status":"inconclusive"}');return 2
    print(json.dumps(r,indent=2));return 0 if r["status"]=="no_observed_regression_and_all_pass" else 1
if __name__=="__main__":sys.exit(main())
