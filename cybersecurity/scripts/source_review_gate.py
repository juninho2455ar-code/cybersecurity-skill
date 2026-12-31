#!/usr/bin/env python3
"""Check declared source review coverage against a frozen file inventory.
No project code execution, no assertion that reviewer evidence is authentic.
"""
import argparse,json,sys,re
from pathlib import PurePosixPath
if __package__:
    from .review_gate import load_record,valid_text
else:
    from review_gate import load_record,valid_text
HEX=re.compile(r"[a-f0-9]{64}\Z")
DOMAINS=("application_entrypoints","identity_sessions","authorization_isolation","inputs_outputs_files","business_integrity","frontend_response_policy","bootstrap_provisioning","public_artifacts","integrations_workers","errors_audit","dependencies_runtime")
SOURCE_EXT={".py",".js",".mjs",".cjs",".ts",".tsx",".jsx",".go",".java",".cs",".rb",".php",".rs",".kt",".swift",".c",".cpp",".html",".vue",".svelte",".sql"}
def canonical(path):
    if not valid_text(path) or len(path)>250 or "\\" in path:return False
    p=PurePosixPath(path)
    return not p.is_absolute() and ".." not in p.parts and p.as_posix()==path and path not in (".","")
def assess(inventory,review):
    issues=[];reviewed=0;partial=0;excluded=0
    if not isinstance(inventory,dict) or not isinstance(review,dict) or not isinstance(inventory.get("files"),list) or not isinstance(review.get("files"),list):
        return {"status":"inconclusive","issues":["invalid records"]}
    if not valid_text(review.get("version_ref")) or not valid_text(review.get("scope_ref")):issues.append("missing version or scope")
    if any(inventory.get(k)!=review.get(k) or not valid_text(inventory.get(k)) for k in ("version_ref","scope_ref")):
        issues.append("inventory version or scope mismatch")
    def index(xs,label):
        found={}
        for x in xs:
            if not isinstance(x,dict) or not canonical(x.get("path")) or x["path"] in found:
                issues.append("invalid or repeated "+label+" path");continue
            found[x["path"]]=x
        return found
    src=index(inventory["files"],"inventory");rev=index(review["files"],"review")
    if not src:issues.append("empty source inventory")
    if src.keys()!=rev.keys():issues.append("source coverage mismatch")
    application_reviewed=0
    for path,x in src.items():
        r=rev.get(path)
        if r is None:continue
        digest=x.get("sha256")
        state=r.get("status")
        if state=="reviewed":
            if (not isinstance(digest,str) or not HEX.fullmatch(digest) or r.get("sha256")!=digest
                or x.get("status")!="parsed" and x.get("status")!="manual_inventory"
                or not valid_text(r.get("evidence_ref")) or not valid_text(r.get("reviewer"))):
                issues.append("reviewed source lacks matching evidence")
            else:
                reviewed+=1
                if x.get("source_kind")=="application_source" and PurePosixPath(path).suffix.lower() in SOURCE_EXT:
                    application_reviewed+=1
        elif state=="partial":
            partial+=1
            if not valid_text(r.get("reason")):issues.append("partial entry lacks reason")
        elif state=="excluded":
            excluded+=1
            if not valid_text(r.get("reason")) or not valid_text(r.get("approval_ref")):
                issues.append("exclusion lacks reason and scope approval")
        else:issues.append("unknown review status")
    domains=review.get("domains")
    if not isinstance(domains,dict) or set(domains)!=set(DOMAINS):
        issues.append("source review domain inventory incomplete")
    else:
        if not isinstance(domains.get("application_entrypoints"),dict) or domains["application_entrypoints"].get("status")!="reviewed":
            issues.append("application entrypoints must be reviewed")
        for k in DOMAINS:
            fact=domains[k]
            if not isinstance(fact,dict):
                issues.append("invalid domain declaration");continue
            state=fact.get("status")
            if state=="reviewed":
                if not valid_text(fact.get("evidence_ref")):issues.append("domain evidence missing")
            elif state=="not_applicable":
                if not valid_text(fact.get("reason")) or not valid_text(fact.get("approval_ref")):
                    issues.append("domain exclusion missing scope approval")
            else:issues.append("domain review pending")
    if not application_reviewed:issues.append("no application source reviewed")
    if partial:issues.append("partial source review remains")
    return {"status":"source_review_record_complete" if not issues else "inconclusive",
            "reviewed":reviewed,"application_source_reviewed":application_reviewed,"partial":partial,"excluded":excluded,"inventory":len(src),"issues":issues,
            "limitation":"Declared file coverage and digest alignment only. Not a proof of source understanding, vulnerability absence, authorization or runtime safety."}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("inventory");p.add_argument("review");a=p.parse_args()
    try:r=assess(load_record(a.inventory),load_record(a.review))
    except (ValueError,OSError,TypeError,RecursionError):
        print('{"status":"inconclusive","issues":["invalid records"]}');return 2
    print(json.dumps(r,indent=2));return 0 if r["status"]=="source_review_record_complete" else 1
if __name__=="__main__":sys.exit(main())
