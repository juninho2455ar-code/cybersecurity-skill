#!/usr/bin/env python3
"""Cross-check a declared, independently reviewed scope plan against gate metadata."""
import argparse,json,sys
if __package__:
    from .review_gate import load_record,evaluate,valid_text
else:
    from review_gate import load_record,evaluate,valid_text

def verify(plan,review):
    problems=[]
    if not isinstance(plan,dict) or not isinstance(review,dict):
        return {"status":"indeterminate","issues":["invalid records"]}
    for field in ("scope_ref","version"):
        if not valid_text(plan.get(field)) or plan[field]!=review.get(field):
            problems.append(field+" missing or mismatched")
    if not valid_text(plan.get("reviewed_plan_ref")):
        problems.append("reviewed plan reference missing")
    def index(items,label):
        if not isinstance(items,list) or not items:
            problems.append(label+" empty/invalid")
            return {}
        result={}
        for item in items:
            if not isinstance(item,dict) or not valid_text(item.get("id")) or item["id"].strip()!=item["id"]:
                problems.append(label+" invalid ID");continue
            if item["id"] in result:
                problems.append(label+" duplicate ID");continue
            result[item["id"]]=item
        return result
    planned=index(plan.get("controls"),"plan")
    actual=index(review.get("controls"),"review")
    if planned.keys()!=actual.keys():
        problems.append("planned/review control inventory mismatch")
    for k,v in planned.items():
        a=actual.get(k)
        if type(v.get("applicable")) is not bool:
            problems.append("planned applicability missing")
            continue
        if not v["applicable"]:
            if not valid_text(v.get("reason")) or not valid_text(v.get("approval_ref")):
                problems.append("planned exclusion lacks reason and review")
        if a and v["applicable"] is not a.get("applicable"):
            problems.append("applicability conflicts with reviewed plan")
    # Do not pass any result as deployment permission. Scope plans may themselves be incomplete or fabricated.
    decision=evaluate(review)
    status=decision["status"]
    if problems and status=="approved_in_scope":
        status="indeterminate"
    return {"status":status,"plan_issues":problems,"review_gate":decision["status"],"planned_controls":len(planned),"review_controls":len(actual),
            "limitation":"Compares declared plan and gate only. Cannot prove plan completeness, independent approval or actual evidence."}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("plan");p.add_argument("review")
    a=p.parse_args()
    try:r=verify(load_record(a.plan),load_record(a.review))
    except (ValueError,OSError,TypeError,RecursionError):
        print('{"status":"indeterminate","issues":["local records invalid"]}');return 2
    print(json.dumps(r,ensure_ascii=False,indent=2))
    return 0 if r["status"]=="approved_in_scope" else 1
if __name__=="__main__":sys.exit(main())
