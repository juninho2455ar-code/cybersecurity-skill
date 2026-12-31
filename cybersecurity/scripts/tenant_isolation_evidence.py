#!/usr/bin/env python3
"""Validate declared multi-tenant test evidence, not actual runtime behavior."""
import argparse,json,sys
if __package__:
    from .review_gate import load_record,valid_text
else:
    from review_gate import load_record,valid_text
SURFACES={
 "api":("authorized_read_write","foreign_object_denied","role_revocation"),
 "database":("own_scope","foreign_scope_denied","atomic_or_context_isolation"),
 "cache":("own_scope","same_object_id_different_tenant","revocation_or_invalidation"),
 "queue":("own_job_effect","foreign_context_denied","delayed_revoked_job_denied"),
 "files":("own_file_access","foreign_file_denied","scope_at_delivery"),
 "exports":("own_export","foreign_export_denied","projection_and_scope_at_delivery"),
}
REQUIRED=frozenset(("api","database"))
def assess(record):
    issues=[];checked=0;excluded=[]
    if not isinstance(record,dict):
        return {"status":"inconclusive","issues":["invalid record"]}
    if any(not valid_text(record.get(k)) for k in ("version","scope_ref","reviewer_ref")):
        issues.append("version/scope/reviewer missing")
    if record.get("environment") not in ("local","staging") or record.get("authorized") is not True or record.get("synthetic_only") is not True:
        issues.append("authorized synthetic test boundary not declared")
    facts=record.get("surfaces")
    if not isinstance(facts,dict) or set(facts)!=set(SURFACES):
        return {"status":"inconclusive","issues":issues+["surface inventory mismatch"]}
    for surface,requirements in SURFACES.items():
        meta=facts[surface]
        if not isinstance(meta,dict):
            issues.append("invalid surface");continue
        if meta.get("applicable") is False:
            if surface in REQUIRED or not valid_text(meta.get("reason")) or not valid_text(meta.get("approval_ref")) or meta.get("version")!=record.get("version") or meta.get("scope_ref")!=record.get("scope_ref") or meta.get("environment")!=record.get("environment") or "cases" in meta:
                issues.append("unsupported exclusion: "+surface)
            else:excluded.append(surface)
            continue
        if meta.get("applicable") is not True:
            issues.append("applicability unknown: "+surface);continue
        cases=meta.get("cases")
        if not isinstance(cases,dict) or set(cases)!=set(requirements):
            issues.append("case inventory mismatch: "+surface);continue
        for case in requirements:
            evidence=cases[case]
            if not isinstance(evidence,dict) or evidence.get("result")!="passed" or evidence.get("version")!=record.get("version") or evidence.get("scope_ref")!=record.get("scope_ref") or evidence.get("environment")!=record.get("environment") or not valid_text(evidence.get("evidence_ref")):
                issues.append("missing/current failed evidence: "+surface+"/"+case)
            else:checked+=1
    return {"status":"declared_isolation_record_complete" if not issues else "inconclusive",
            "checked_cases":checked,"excluded_surfaces":excluded,"issues":issues,
            "limitation":"Only structure and declared evidence, not proof of test execution, isolation, authorship, deployment or security."}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("record");a=p.parse_args()
    try:r=assess(load_record(a.record))
    except (OSError,ValueError,TypeError,RecursionError):print('{"status":"inconclusive"}');return 2
    print(json.dumps(r,indent=2));return 0 if r["status"]=="declared_isolation_record_complete" else 1
if __name__=="__main__":sys.exit(main())
