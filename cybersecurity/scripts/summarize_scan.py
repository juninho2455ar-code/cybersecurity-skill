#!/usr/bin/env python3
"""Summarize already-generated local SARIF/npm audit reports without echoing content.
No scanning, registry calls, uploads, package installs or source file reads.
"""
import argparse, json, sys
if __package__:
    from .review_gate import load_record
else:
    from review_gate import load_record

def summarize(kind, data):
    if not isinstance(data,dict):
        raise ValueError("invalid")
    if kind=="sarif":
        if data.get("version")!="2.1.0" or not isinstance(data.get("runs"),list) or not data["runs"]:
            raise ValueError("invalid SARIF")
        counts=dict.fromkeys(("error","warning","note","none","unknown"),0)
        incomplete=0
        for run in data["runs"]:
            if not isinstance(run,dict) or not isinstance(run.get("results"),list):
                raise ValueError("invalid run")
            invocations=run.get("invocations",[])
            if not isinstance(invocations,list):raise ValueError("invalid invocations")
            if not invocations or any(not isinstance(i,dict) or i.get("executionSuccessful") is not True for i in invocations):
                incomplete+=1
            for result in run["results"]:
                if not isinstance(result,dict):raise ValueError("invalid result")
                level=result.get("level")
                counts[level if isinstance(level,str) and level in counts else "unknown"]+=1
        return {"status":"review_required","format":"sarif","counts":counts,"runs_without_explicit_success":incomplete,
                "limitations":"Level is scanner metadata, not severity confirmed by cybersecurity; no result texts, paths or rules are echoed. Empty result set is not proof."}
    if kind=="npm-audit":
        metadata=data.get("metadata")
        if data.get("error") or type(data.get("auditReportVersion")) is not int or data["auditReportVersion"]!=2 or not isinstance(metadata,dict):
            raise ValueError("invalid audit")
        counts=metadata.get("vulnerabilities")
        levels=("info","low","moderate","high","critical","total")
        if not isinstance(counts,dict) or any(type(counts.get(k)) is not int or counts[k]<0 for k in levels):
            raise ValueError("invalid counts")
        if counts["total"]!=sum(counts[k] for k in levels[:-1]):
            raise ValueError("inconsistent counts")
        return {"status":"review_required","format":"npm-audit","counts":{k:counts[k] for k in levels},
                "limitations":"Declared aggregate counts only; validate applicability, version, scope, advisory freshness, dependency paths and false positives separately. Zero is not proof."}
    raise ValueError("unknown format")

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("kind",choices=("sarif","npm-audit"))
    p.add_argument("file")
    args=p.parse_args()
    try:
        out=summarize(args.kind,load_record(args.file))
    except (ValueError,TypeError,OSError,RecursionError):
        print('{"status":"incomplete","error":"relatório inválido, não suportado ou indisponível"}')
        return 2
    print(json.dumps(out,ensure_ascii=False,indent=2))
    return 0 # parse succeeded, not a security approval
if __name__=="__main__":
    sys.exit(main())
