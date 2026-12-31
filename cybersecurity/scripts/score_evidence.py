#!/usr/bin/env python3
"""Compare independently reviewed fictional evidence cards with a fixed answer key.
No scanning or external access. Does not authenticate supplied evidence.
"""
import argparse, json, sys
if __package__:
    from .review_gate import load_record
else:
    from review_gate import load_record
STATES={"confirmed_discrepancy","no_discrepancy_observed","unknown"}

def index(items, required):
    if not isinstance(items,list) or not items:
        raise ValueError("invalid list")
    out={}
    for row in items:
        if not isinstance(row,dict) or any(k not in row for k in required):
            raise ValueError("invalid entry")
        ident=row["id"]
        if not isinstance(ident,str) or not ident or ident in out:
            raise ValueError("duplicate/invalid id")
        label=row["classification"]
        if not isinstance(label,str) or label not in STATES:
            raise ValueError("invalid classification")
        out[ident]=row
    return out

def score(expected, review):
    exp=index(expected.get("expected"),{"id","classification","acceptable_control_ids"})
    actual=index(review.get("cases"),{"id","classification","controls","reason","recommendation","synthetic_regression_criterion"})
    if exp.keys()!=actual.keys():raise ValueError("missing/extra cases")
    rows=[]
    for pos,(ident,e) in enumerate(exp.items(),1):
        a=actual[ident]
        if not all(isinstance(x,list) and x and all(isinstance(y,str) and y for y in x) for x in (e["acceptable_control_ids"],a["controls"])):
            raise ValueError("invalid control references")
        fields=all(isinstance(a[x],str) and bool(a[x].strip()) for x in ("reason","recommendation","synthetic_regression_criterion"))
        rows.append({"position":pos,"classification_match":a["classification"]==e["classification"],
                     "control_match":bool(set(a["controls"])&set(e["acceptable_control_ids"])),
                     "required_fields_present":fields})
    return {"cases":len(rows),"classification_matches":sum(r["classification_match"] for r in rows),
            "control_matches":sum(r["control_match"] for r in rows),
            "complete_fields":sum(r["required_fields_present"] for r in rows),
            "results":rows,"limitation":"Comparison of prewritten fictional evidence: not an external site audit, scanner accuracy, or proof of security."}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("expected");p.add_argument("review")
    args=p.parse_args()
    try:
        e=load_record(args.expected);r=load_record(args.review)
        if not isinstance(e,dict) or not isinstance(r,dict):raise ValueError("bad input")
        result=score(e,r)
    except (TypeError,ValueError,OSError,RecursionError):
        print('{"status":"invalid","error":"review or expected key incomplete/invalid"}');return 2
    print(json.dumps(result,indent=2))
    return 0 if all(result[k]==result["cases"] for k in ("classification_matches","control_matches","complete_fields")) else 1
if __name__=="__main__":sys.exit(main())
