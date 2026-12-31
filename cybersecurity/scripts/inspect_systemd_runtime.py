#!/usr/bin/env python3
"""Read selected effective systemd properties on an explicitly authorized local host.
No discovery, elevation, remote host, environment, secrets, service mutation or shell.
Systemd service manager's metadata is not proof of process isolation or a pentest.
"""
import argparse,json,os,re,subprocess,sys
if __package__:
    from .inspect_config_files import user_status,row
else:
    from inspect_config_files import user_status,row

PROPERTIES=("LoadState","ActiveState","User","DynamicUser","NoNewPrivileges","PrivateTmp","ProtectSystem")
UNIT=re.compile(r"[A-Za-z0-9][A-Za-z0-9_.@-]{0,99}\.service\Z")
MAX=8192
RULES=("SYS-01","SYS-02","SYS-03","SYS-04")
def unknown():return {"status":"inconclusive","scope":"systemd_manager_metadata_only","results":[row(k,"inconclusive") for k in RULES]}
def parse(raw):
    if type(raw) is not bytes or len(raw)>MAX:return unknown()
    try:s=raw.decode("utf-8")
    except UnicodeError:return unknown()
    if any(ord(c)<32 and c not in ("\n","\r") or ord(c)==127 for c in s):return unknown()
    vals={}
    for line in s.splitlines():
        if "=" not in line:return unknown()
        k,v=line.split("=",1)
        if k not in PROPERTIES or k in vals or len(v)>256:return unknown()
        vals[k]=v
    if (set(vals)!=set(PROPERTIES) or vals["LoadState"]!="loaded"
      or vals["ActiveState"] not in ("active","reloading","inactive","failed","activating","deactivating","maintenance","refreshing")
      or vals["DynamicUser"] not in ("yes","no")):return unknown()
    def bool_status(k):
        return "pass" if vals[k]=="yes" else "gap" if vals[k]=="no" else "inconclusive"
    user=vals["User"]
    if vals["DynamicUser"]=="yes" and not user:us="inconclusive"
    elif ":" in user:us="inconclusive"
    else:us=user_status(user or None)
    ps=vals["ProtectSystem"]
    protect="pass" if ps in ("full","strict") else "gap" if ps in ("no","yes") else "inconclusive"
    rows=[row("SYS-01",us),row("SYS-02",bool_status("NoNewPrivileges")),row("SYS-03",bool_status("PrivateTmp")),row("SYS-04",protect)]
    return {"status":"observed","scope":"systemd_manager_metadata_only","service_active":vals["ActiveState"]=="active","results":rows}

def collect(unit,authorized_local,runner=subprocess.run):
    if authorized_local is not True or type(unit) is not str or not UNIT.fullmatch(unit):return unknown()
    # Fixed local executable and arguments. No D-Bus host or arbitrary options.
    args=["/usr/bin/systemctl","--system","--no-pager","--no-ask-password","show",
          "--property="+",".join(PROPERTIES),"--",unit]
    try:
        p=runner(args,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,
                 timeout=5,check=False,env={"PATH":os.defpath,"LANG":"C","LC_ALL":"C"})
        if p.returncode!=0:return unknown()
        return parse(p.stdout)
    except (OSError,subprocess.TimeoutExpired,ValueError,TypeError):return unknown()
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--authorized-local",action="store_true",help="confirm the selected local service is within authorized scope")
    p.add_argument("unit");a=p.parse_args()
    r=collect(a.unit,a.authorized_local);print(json.dumps(r,indent=2))
    if r["status"]!="observed":return 2
    return 1 if any(x["status"]=="gap" for x in r["results"]) else 2 if any(x["status"]=="inconclusive" for x in r["results"]) else 0
if __name__=="__main__":sys.exit(main())
