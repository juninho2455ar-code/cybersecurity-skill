#!/usr/bin/env python3
"""Create a prioritized review queue; never mark controls as not applicable."""
import argparse
import csv
from pathlib import Path
import sys
if __package__:
    from .control_catalog import build
else:
    from control_catalog import build

PROFILES={
    "web":{"AP","WEB","INF","SEC","SUP","OBS","RES","IR","GATE"},
    "saas":{"AP","WEB","INF","SEC","SUP","OBS","RES","IR","GATE","IAM","AUTHZ","RISK"},
    "finance":{"AP","WEB","INF","SEC","SUP","OBS","RES","IR","GATE","IAM","AUTHZ","FIN","RISK"},
    "sensitive":{"AP","WEB","INF","SEC","SUP","OBS","RES","IR","GATE","IAM","AUTHZ","RISK"}
}
FEATURES={
    "accounts":{"IAM","AUTHZ"},
    "admin":{"IAM","AUTHZ","OBS","RISK"},
    "uploads":{"ARQ","AP","AUTHZ"},
    "payments":{"FIN","IAM","AUTHZ","OBS","RES","RISK"},
    "workers":{"AP","AUTHZ","RES","OBS"},
    "containers":{"INF","SEC"},
    "personal-data":{"SEC","IAM","AUTHZ","ARQ","IR"},
}

def select(records,profile,features):
    if profile not in PROFILES or any(f not in FEATURES for f in features):
        raise ValueError("unknown profile/feature")
    priority=set(PROFILES[profile])
    for f in features:priority.update(FEATURES[f])
    rows=[]
    for entry in records:
        domain=entry["control_id"].split("-",1)[0]
        is_priority=domain in priority
        rows.append({"control_id":entry["control_id"],"priority":"review_first" if is_priority else "assess_applicability",
                     "reference":entry["reference"],"rule":entry["rule_summary"],
                     "component":"","applicability":"to_assess","status":"not_tested","evidence":"","owner":""})
    return sorted(rows,key=lambda x:(x["priority"]!="review_first",x["control_id"]))

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--profile",choices=PROFILES,required=True)
    p.add_argument("--feature",choices=FEATURES,action="append",default=[])
    args=p.parse_args()
    try:rows=select(build(Path(__file__).resolve().parents[1]),args.profile,args.feature)
    except (ValueError,OSError,UnicodeError):
        print("Catálogo indisponível.",file=sys.stderr);return 2
    if not rows:return 2
    writer=csv.DictWriter(sys.stdout,fieldnames=list(rows[0].keys()),lineterminator="\n")
    writer.writeheader();writer.writerows(rows)
    return 0
if __name__=="__main__":sys.exit(main())
