#!/usr/bin/env python3
"""Compose source coverage and control-plan review gates, local metadata only."""
import argparse,json,sys
if __package__:
    from .source_review_gate import assess
    from .verify_review_plan import verify
    from .review_gate import load_record
else:
    from source_review_gate import assess
    from verify_review_plan import verify
    from review_gate import load_record

def check(inventory,source,plan,review):
    a=assess(inventory,source);b=verify(plan,review)
    bound=(isinstance(source,dict) and isinstance(review,dict)
           and source.get("version_ref")==review.get("version")
           and source.get("scope_ref")==review.get("scope_ref"))
    if b["status"]=="blocked":status="blocked"
    elif a["status"]=="source_review_record_complete" and b["status"]=="approved_in_scope" and bound:
        status="declared_review_complete"
    else:status="indeterminate"
    return {"status":status,"source_gate":a["status"],"control_gate":b["status"],"scope_version_match":bool(bound),
            "limitation":"Composed declarations, not proof of security, actual control coverage, identity, or deployment authorization."}
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("inventory");p.add_argument("source_review");p.add_argument("plan");p.add_argument("review");a=p.parse_args()
    try:r=check(*[load_record(x) for x in (a.inventory,a.source_review,a.plan,a.review)])
    except (ValueError,OSError,KeyError,TypeError,RecursionError):
        print('{"status":"indeterminate"}');return 2
    print(json.dumps(r,indent=2));return 0 if r["status"]=="declared_review_complete" else 1
if __name__=="__main__":sys.exit(main())
