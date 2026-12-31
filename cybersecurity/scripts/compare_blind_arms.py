#!/usr/bin/env python3
"""Paired static review metrics for frozen source cases: skill vs baseline.
No project execution or access to a hidden key until caller provides it.
Uncertain truth is separate; missing prediction never correct.
"""
import json,sys,argparse
from collections import Counter
from pathlib import Path
LABELS={"gap","pass","inconclusive"}
COHORTS=("python","node","juice")
def idx(rows,field):
    if type(rows) is not list:raise ValueError("invalid records")
    out={}
    for r in rows:
        if type(r) is not dict or type(r.get("id")) is not str or not r["id"] or r["id"] in out or r.get(field) not in LABELS:
            raise ValueError("invalid or duplicate case")
        out[r["id"]]=r
    return out
def div(a,b):return round(a/b,6) if b else None
def metrics(rows,arm):
    m={e:{p:0 for p in ("gap","pass","inconclusive","missing")} for e in LABELS}
    for r in rows:m[r["expected"]][r[arm]]+=1
    tp=m["gap"]["gap"];fp=m["pass"]["gap"];tn=m["pass"]["pass"];fn=m["gap"]["pass"]
    n=len(rows);pos=sum(m["gap"].values());neg=sum(m["pass"].values())
    exact=sum(m[x][x] for x in LABELS)
    return {"n":n,"expected_gap":pos,"expected_pass":neg,"expected_inconclusive":sum(m["inconclusive"].values()),
            "tp":tp,"tn":tn,"fp":fp,"fn_explicit":fn,
            "missed_gap_including_abstention":pos-tp,
            "abstentions":sum(m[x]["inconclusive"] for x in LABELS),
            "missing":sum(m[x]["missing"] for x in LABELS),
            "overclaims_on_unknown":m["inconclusive"]["gap"]+m["inconclusive"]["pass"],
            "precision":div(tp,tp+fp),"recall_including_abstention":div(tp,pos),
            "specificity_including_abstention":div(tn,neg),"exact_accuracy":div(exact,n),
            "matrix":m}
def group(rows):
    p=Counter()
    for r in rows:
        sc=r["skill"]==r["expected"];bc=r["base"]==r["expected"]
        p["both_correct" if sc and bc else "skill_only_correct" if sc else "baseline_only_correct" if bc else "neither_correct"]+=1
    return {"skill":metrics(rows,"skill"),"baseline":metrics(rows,"base"),"paired":dict(p)}
def compare(groups):
    rows=[]
    for cohort,key,skill,base in groups:
        e=idx(key["cases"],"expected");s=idx(skill["cases"],"predicted");b=idx(base["cases"],"predicted")
        if not e or set(s)-set(e) or set(b)-set(e):raise ValueError("unexpected case")
        for id,x in e.items():
            domain=x.get("domain")
            if type(domain) is not str or not domain.strip():raise ValueError("missing domain")
            rows.append({"cohort":cohort,"id":id,"domain":domain,"expected":x["expected"],
                         "skill":s.get(id,{}).get("predicted","missing"),"base":b.get(id,{}).get("predicted","missing"),
                         "category":x.get("category"),"skill_categories":s.get(id,{}).get("categories",[]),
                         "baseline_categories":b.get(id,{}).get("categories",[])})
    if not rows:raise ValueError("empty comparison")
    return {"total":group(rows),"by_cohort":{k:group([r for r in rows if r["cohort"]==k]) for k in sorted({r["cohort"] for r in rows})},
            "by_domain":{k:group([r for r in rows if r["domain"]==k]) for k in sorted({r["domain"] for r in rows})},
            "rows":rows,"limitation":"Paired source-review property labels for chosen training samples. Curated domains may be correlated. Does not measure runtime safety or causal generalization."}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("directory");p.add_argument("--cohort",choices=(*COHORTS,"finance-pairs"));a=p.parse_args()
    root=Path(a.directory)
    try:
        groups=[]
        for c in ((a.cohort,) if a.cohort else COHORTS):
            def load(n):return json.loads((root/n).read_text(encoding="utf-8"))
            groups.append((c,load(c+"-key.json"),load(c+"-skill.json"),load(c+"-base.json")))
        print(json.dumps(compare(groups),indent=2,ensure_ascii=False));return 0
    except (ValueError,KeyError,OSError,TypeError):print('{"status":"invalid records"}');return 2
if __name__=="__main__":sys.exit(main())
