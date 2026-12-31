#!/usr/bin/env python3
"""Score frozen static-config predictions vs independent expected labels.
No source execution, network, labels guessed from missing records or statistics
interpreted as general vulnerability detection. Inconclusive labels separate.
"""
import argparse,json,sys
from pathlib import Path
from collections import Counter
if __package__:
    from .review_gate import load_record
else:
    from review_gate import load_record
LABELS={"pass","gap","inconclusive"}
def identity(project,x):
    if not isinstance(x,dict):raise ValueError("invalid record")
    values=(project,x.get("path"),x.get("rule"),x.get("service"))
    if not all(type(y) is str and y and len(y)<=160 for y in values[:3]) or (values[3] is not None and (type(values[3]) is not str or not values[3] or len(values[3])>160)):
        raise ValueError("invalid identity")
    return values
def score(key,predictions):
    if not isinstance(key,dict) or not isinstance(predictions,dict) or type(key.get("schema")) is not int or key["schema"]!=1 or type(predictions.get("schema")) is not int or predictions["schema"]!=1:
        raise ValueError("invalid schema")
    expected={};observed={}
    for p in key["projects"]:
        if not isinstance(p,dict) or not isinstance(p.get("records"),list):raise ValueError("invalid project")
        for x in p["records"]:
            k=identity(p["project"],x)
            if x["expected"] not in LABELS or k in expected:raise ValueError("invalid expected record")
            expected[k]=x["expected"]
    for x in predictions["predictions"]:
        k=identity(x["project"],x)
        if x["predicted"] not in LABELS or k in observed:raise ValueError("invalid observed record")
        observed[k]=x["predicted"]
    if not expected or set(observed)-set(expected):raise ValueError("empty key or unexpected prediction identity")
    missing=set(expected)-set(observed)
    matrix={e:{o:0 for o in sorted(LABELS)} for e in sorted(LABELS)}
    mismatches=[]
    for k,e in expected.items():
        o=observed.get(k,"inconclusive");matrix[e][o]+=1
        if e!=o or k in missing:
            mismatches.append(dict(project=k[0],path=k[1],rule=k[2],service=k[3],expected=e,predicted=o,missing=k in missing))
    tp=matrix["gap"]["gap"];fp=matrix["pass"]["gap"]
    tn=matrix["pass"]["pass"];fn=matrix["gap"]["pass"]
    ag=matrix["gap"]["inconclusive"];ap=matrix["pass"]["inconclusive"]
    i_as_gap=matrix["inconclusive"]["gap"];i_as_pass=matrix["inconclusive"]["pass"]
    def frac(a,b):return round(a/b,6) if b else None
    precision=frac(tp,tp+fp);recall=frac(tp,tp+fn+ag)
    return {"observations":len(expected),"missing_predictions":len(missing),"matrix":matrix,
            "true_positive":tp,"false_positive":fp,"true_negative":tn,"false_negative":fn,
            "abstained_expected_gap":ag,"abstained_expected_pass":ap,
            "overclaims_on_inconclusive":i_as_gap+i_as_pass,
            "precision_gap_on_determinate_key":precision,
            "recall_gap_including_abstentions":recall,
            "false_positive_rate_including_abstentions":frac(fp,fp+tn+ap),
            "determinate_decision_coverage":frac(tp+fp+tn+fn,tp+fp+tn+fn+ag+ap),
            "exact_label_accuracy":frac(sum(e==observed[k] for k,e in expected.items() if k in observed),len(expected)),
            "mismatches":mismatches,
            "limitation":"Metrics for selected configuration rule observations only; no unknown application vulnerability detection, no site audit, not a certification."}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("key");p.add_argument("predictions");a=p.parse_args()
    try:r=score(load_record(a.key),load_record(a.predictions))
    except (ValueError,KeyError,TypeError,OSError,RecursionError):
        print('{"status":"invalid records"}');return 2
    print(json.dumps(r,indent=2));return 0
if __name__=="__main__":sys.exit(main())
