#!/usr/bin/env python3
"""Inspect only shipped inactive hardening examples. No systemctl, Docker or deployment."""
import configparser,json,sys
from pathlib import Path
if __package__:
    from .review_gate import load_record
else:
    from review_gate import load_record
ROOT=Path(__file__).resolve().parents[1]
def assess(unit,compose):
    # Exact deliberately inert sample profile. This is not an arbitrary
    # Compose/systemd security linter; deviations require explicit review.
    expected_unit={"Description":"cybersecurity isolated web workload example","After":"network.target"}
    expected_service={"Type":"simple","User":"cybersecurity-example","Group":"cybersecurity-example",
        "ExecStart":"/nonexistent/replace-with-reviewed-executable","WorkingDirectory":"/opt/cybersecurity-example",
        "NoNewPrivileges":"true","PrivateTmp":"true","PrivateDevices":"true","ProtectSystem":"strict",
        "ProtectHome":"true","ProtectKernelTunables":"true","ProtectKernelModules":"true",
        "ProtectControlGroups":"true","RestrictSUIDSGID":"true","CapabilityBoundingSet":"",
        "AmbientCapabilities":"","UMask":"0077","StateDirectory":"cybersecurity-example",
        "ReadWritePaths":"/var/lib/cybersecurity-example","TasksMax":"64","MemoryMax":"256M",
        "CPUQuota":"50%","TimeoutStopSec":"15","Restart":"no"}
    expected_compose={"services":{"fictional-web":{"image":"example.invalid/replace-with-reviewed-digest:placeholder",
        "profiles":["explicit-review-only"],"user":"10001:10001","read_only":True,"cap_drop":["ALL"],
        "security_opt":["no-new-privileges:true"],"privileged":False,
        "tmpfs":["/tmp:size=16m,mode=0700,noexec,nosuid,nodev"],"mem_limit":"256m","cpus":0.5,
        "pids_limit":64,"restart":"no","network_mode":"none","ports":[],"volumes":[]}}}
    def exact(a,b):
        if type(a) is not type(b):return False
        if isinstance(a,dict):return a.keys()==b.keys() and all(exact(a[k],v) for k,v in b.items())
        if isinstance(a,list):return len(a)==len(b) and all(exact(x,y) for x,y in zip(a,b))
        return a==b
    errors=[]
    if (set(unit.sections())!={"Unit","Service"} or unit.defaults()
            or dict(unit["Unit"])!=expected_unit or dict(unit["Service"])!=expected_service):
        errors.append("systemd fixture differs from known inactive profile")
    if not exact(compose,expected_compose):
        errors.append("compose fixture differs from known inactive profile")
    return {"status":"declared_examples_match" if not errors else "incomplete","issues":errors,
            "limitation":"Exact static comparison against two shipped inactive templates; no syntax/runtime/platform enforcement verification."}

def main():
    try:
        unit=configparser.ConfigParser(interpolation=None);unit.optionxform=str
        with (ROOT/"templates/systemd-web.service.example").open() as f:unit.read_file(f)
        c=load_record(ROOT/"templates/compose-web.json.example")
        result=assess(unit,c)
    except (OSError,ValueError,KeyError,TypeError,configparser.Error):
        print('{"status":"incomplete","issues":["template unavailable"]}');return 2
    print(json.dumps(result,indent=2));return 0 if result["status"]=="declared_examples_match" else 1
if __name__=="__main__":sys.exit(main())
