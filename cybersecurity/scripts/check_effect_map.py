#!/usr/bin/env python3
"""Validate declared alternate-interface coverage across the same business effect.
Local JSON metadata only; not source discovery or a security attestation.
"""
import argparse,json,sys,re
if __package__:
    from .review_gate import load_record,valid_text
else:
    from review_gate import load_record,valid_text

IDENTIFIER=re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,79}\Z")
def canonical_id(value):
    return isinstance(value,str) and IDENTIFIER.fullmatch(value) is not None

def assess(record):
    if not isinstance(record,dict):return {"status":"incomplete","issues":["object required"]}
    issues=[]
    def indexed(key):
        records=record.get(key)
        if not isinstance(records,list) or not records:
            issues.append(key+" missing");return {}
        result={}
        for i,o in enumerate(records):
            if not isinstance(o,dict) or not canonical_id(o.get("id")):
                issues.append(f"{key}[{i}] invalid ID");continue
            if o["id"] in result:issues.append(f"{key}[{i}] duplicate");continue
            result[o["id"]]=o
        return result
    ops=indexed("operations");groups=indexed("effects")
    linked={}
    contracts=set()
    for i,e in enumerate(groups.values()):
        base=f"effects[{i}]"
        if type(e.get("critical")) is not bool:issues.append(base+" risk missing")
        for field in ("effect_contract","decision_policy","tenant_policy","failure_policy","owner"):
            if not valid_text(e.get(field)):issues.append(base+" "+field+" missing")
        contract=e.get("effect_contract")
        if valid_text(contract):
            canonical=" ".join(contract.casefold().split())
            if canonical in contracts:issues.append(base+" duplicate canonical effect contract")
            contracts.add(canonical)
        refs=e.get("interfaces")
        if not isinstance(refs,list) or not refs or not all(isinstance(x,str) for x in refs):
            issues.append(base+" interface list invalid");continue
        if len(set(refs))!=len(refs):issues.append(base+" duplicate interface")
        for ref in refs:
            if ref not in ops:issues.append(base+" unknown interface");continue
            if ref in linked:issues.append(base+" interface linked to multiple effects")
            linked[ref]=e["id"]
            o=ops[ref]
            if o.get("kind") not in ("http","worker","webhook","job","service","realtime"):
                issues.append(base+" interface type invalid")
            for field in ("decision_policy","tenant_policy","failure_policy"):
                if o.get(field)!=e.get(field) or not valid_text(o.get(field)):
                    issues.append(base+" inconsistent interface "+field)
            for field in ("identity_ref","effect_boundary_ref","test_ref","owner"):
                if not valid_text(o.get(field)):issues.append(base+" interface "+field+" missing")
            if o.get("server_enforced") is not True:issues.append(base+" interface server enforcement not declared")
            if e.get("critical") is True:
                if o.get("reauthorize_at_effect") is not True:issues.append(base+" critical effect current authorization missing")
                if not valid_text(o.get("audit_ref")):issues.append(base+" critical audit missing")
    if set(ops)-set(linked):issues.append("operation without effect group")
    return {"status":"incomplete" if issues else "declaration_complete","issues":issues,
            "counts":{"operations":len(ops),"effect_groups":len(groups)},
            "limitation":"Checks declared coverage only; does not authenticate references, infer routes, or verify authorization."}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("file")
    a=p.parse_args()
    try:r=assess(load_record(a.file))
    except (ValueError,OSError,TypeError,RecursionError):
        print('{"status":"incomplete","issues":["invalid local declaration"]}');return 2
    print(json.dumps(r,indent=2));return 0 if r["status"]=="declaration_complete" else 1
if __name__=="__main__":sys.exit(main())
