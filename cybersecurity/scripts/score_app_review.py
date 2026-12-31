#!/usr/bin/env python3
"""Compare independently labeled source-review cases and frozen predictions.
Reuses the configuration benchmark confusion-matrix convention; no code runs.
"""
import argparse,json,sys
if __package__:
    from .review_gate import load_record
    from .score_config_benchmark import score
else:
    from review_gate import load_record
    from score_config_benchmark import score
def convert(key,review):
    if not isinstance(key,dict) or not isinstance(review,dict) or type(key.get("schema")) is not int or key["schema"]!=1 or type(review.get("schema")) is not int or review["schema"]!=1:
        raise ValueError("invalid record")
    projects=[];pred=[]
    for p in key["projects"]:
        records=[]
        for x in p["records"]:
            records.append({"path":x["path"],"rule":x["case_id"],"service":None,"expected":x["expected"]})
        projects.append({"project":p["project"],"records":records})
    for p in review["projects"]:
        for x in p["records"]:
            if not isinstance(x.get("evidence"),str) or not x["evidence"].strip() or not isinstance(x.get("rationale"),str) or not x["rationale"].strip():
                raise ValueError("prediction without justification")
            pred.append({"project":p["project"],"path":x["path"],"rule":x["case_id"],"service":None,"predicted":x["predicted"]})
    r=score({"schema":1,"projects":projects},{"schema":1,"predictions":pred})
    r["limitation"]="Metrics for selected independent synthetic source-review contracts only, not general vulnerability discovery or live audit. Evidence fields are declared, not authenticated by this scorer."
    return r
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("key");p.add_argument("review");a=p.parse_args()
    try:r=convert(load_record(a.key),load_record(a.review))
    except (ValueError,KeyError,TypeError,AttributeError,OSError,RecursionError):
        print('{"status":"invalid records"}');return 2
    print(json.dumps(r,indent=2));return 0
if __name__=="__main__":sys.exit(main())
