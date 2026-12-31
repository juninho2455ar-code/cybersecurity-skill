#!/usr/bin/env python3
"""Repeat the fixed shipped configuration benchmark, local inert files only."""
import json
import sys
from pathlib import Path
if __package__:
    from .inspect_config_files import inspect,read_selected,unique,bad_const
    from .score_config_benchmark import score
    from .review_gate import load_record
else:
    from inspect_config_files import inspect,read_selected,unique,bad_const
    from score_config_benchmark import score
    from review_gate import load_record
ROOT=Path(__file__).resolve().parents[1]/"benchmarks/config-holdout"
PROJECTS=("booking-desk","document-desk","invoice-hub","metrics-lab","parcel-registry")
FILES=(("Dockerfile","dockerfile"),("app.service","systemd"),("compose.json","compose"))
def predictions():
    rows=[]
    for project in PROJECTS:
        for file,kind in FILES:
            p=ROOT/"projects"/project/file
            r=inspect(p,kind);aliases={}
            if kind=="compose":
                data=json.loads(read_selected(p),object_pairs_hook=unique,parse_constant=bad_const)
                aliases={f"service-{i}":name for i,name in enumerate(sorted(data["services"]),1)}
            for x in r["results"]:
                rows.append(dict(project=project,path=file,rule=x["rule"],service=aliases.get(x["service"],x["service"]),
                                 predicted=x["status"],sha256=r["sha256"]))
    return {"schema":1,"predictions":rows}
def main():
    try:r=score(load_record(ROOT/"evidence/key.json"),predictions())
    except (ValueError,OSError,TypeError,KeyError,RecursionError):
        print('{"status":"benchmark invalid"}');return 2
    print(json.dumps(r,indent=2));return 0
if __name__=="__main__":sys.exit(main())
