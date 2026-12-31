#!/usr/bin/env python3
"""Read-only inspection of explicitly selected local configuration files.

Checks narrowly defined static hardening requirements, not runtime state.
No shell, network, imports from the inspected project, discovery or execution.
Output contains rule IDs, service aliases, source line numbers and statuses,
never values, environment variables, command text or secrets.
"""
import argparse
import hashlib
import json
import os
import re
import stat
import sys
from pathlib import Path

MAX_BYTES=128*1024
RULES={"dockerfile":("DKR-01","DKR-02"),"systemd":("SYS-01","SYS-02","SYS-03","SYS-04"),
       "compose":("CMP-01","CMP-02","CMP-03","CMP-04")}
NAME=re.compile(r"[A-Za-z0-9_.-]{1,80}\Z")
DOCKER_DIRECTIVES=frozenset("FROM RUN CMD LABEL MAINTAINER EXPOSE ENV ADD COPY ENTRYPOINT VOLUME USER WORKDIR ARG ONBUILD STOPSIGNAL HEALTHCHECK SHELL".split())
USER=re.compile(r"[A-Za-z_][A-Za-z0-9_-]{0,63}\Z")
class InputError(ValueError): pass

def read_selected(path):
    # Local selected file only, stable and trusted ancestors required. Reject
    # symlinks along the path and non-regular last component before reading.
    p=Path(path).absolute()
    if any(x==".." for x in p.parts) or any(q.is_symlink() for q in (p,*p.parents)):
        raise InputError("invalid local file")
    if not hasattr(os,"O_NOFOLLOW") or not hasattr(os,"O_NONBLOCK"):
        raise InputError("unsupported file boundary")
    fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    try:
        before=os.fstat(fd)
        if not stat.S_ISREG(before.st_mode) or before.st_size>MAX_BYTES:
            raise InputError("invalid local file")
        with os.fdopen(fd,"rb",closefd=False) as stream:
            data=stream.read(MAX_BYTES+1)
        after=os.fstat(fd)
        if len(data)>MAX_BYTES or (before.st_size,before.st_mtime_ns,before.st_ino)!=(after.st_size,after.st_mtime_ns,after.st_ino):
            raise InputError("file changed or exceeded limit")
        return data
    finally:os.close(fd)

def row(rule,status,line=None,service=None):
    return {"rule":rule,"service":service,"status":status,"line":line}
def user_status(value,missing="gap"):
    if value is None:return missing
    if type(value) is int:value=str(value)
    if type(value) is not str:return "inconclusive"
    # Docker permits user:group. Classify only user part; group and effective
    # UID inside the image require separate runtime verification.
    if value.count(":")>1:return "inconclusive"
    parts=value.split(":")
    if len(parts)==2 and not (parts[1].isdigit() or USER.fullmatch(parts[1])):
        return "inconclusive"
    name=parts[0]
    if name.isascii() and name.isdigit():
        if len(name)>10:return "inconclusive"
        return "gap" if int(name)==0 else "pass"
    if not USER.fullmatch(name):return "inconclusive"
    return "gap" if name.casefold()=="root" else "pass"

def dockerfile(text):
    last={};seen=False;opaque=False
    # Join ordinary default backslash continuations so RUN/ENV lines
    # cannot be interpreted as independent directives. Heredoc / alternate
    # escape syntax is outside this parser's supported profile.
    pending="";start=None
    for i,line in enumerate(text.splitlines(),1):
        stripped=line.strip()
        if not stripped:continue
        if stripped.startswith("#"):
            if re.match(r"#\s*escape\s*=",stripped,re.I):opaque=True
            continue
        if start is None:start=i
        if stripped.endswith(chr(92)):
            pending+=stripped[:-1]+" "
            continue
        logical=pending+stripped;pending="";number=start;start=None
        if "<<" in logical:opaque=True
        parts=logical.split(None,1)
        if not parts:continue
        keyword=parts[0].upper();value=parts[1].strip() if len(parts)>1 else ""
        if keyword not in DOCKER_DIRECTIVES:opaque=True
        if keyword=="FROM":
            if not value:opaque=True
            seen=True;last={}
        elif seen and keyword in ("USER","HEALTHCHECK"):
            last[keyword]=(value,number)
    if start is not None:opaque=True
    if not seen or opaque:return [row(k,"inconclusive") for k in RULES["dockerfile"]]
    user=last.get("USER");health=last.get("HEALTHCHECK")
    hs="gap"
    if health:
        value=health[0]
        if value.upper()=="NONE":hs="gap"
        elif re.match(r"(?:--[a-z-]+=[^\s]+\s+)*CMD\s+\S",value,re.I):hs="pass"
        else:hs="inconclusive"
    return [row("DKR-01",user_status(user[0] if user else None),user[1] if user else None),
            row("DKR-02",hs,health[1] if health else None)]

def systemd(text):
    values={};section=None;seen=False;opaque=False
    keys={"User","NoNewPrivileges","PrivateTmp","ProtectSystem"}
    for i,line in enumerate(text.splitlines(),1):
        s=line.strip()
        if not s or s.startswith(("#",";")):continue
        if s.endswith("\\"):opaque=True
        if s.startswith("[") and s.endswith("]"):
            section=s[1:-1]
            if section=="Service":seen=True
            continue
        if section!="Service":continue
        if "=" not in s:opaque=True;continue
        k,v=[x.strip() for x in s.split("=",1)]
        if k in keys:
            if k in values: values[k]=(None,i) # repeated/overridden: do not infer
            else:values[k]=(v,i)
    if not seen or opaque:return [row(k,"inconclusive") for k in RULES["systemd"]]
    def boolean(k,allowed):
        if k not in values:return "gap",None
        val,line=values[k]
        if val is None:return "inconclusive",line
        if val.lower() in allowed:return "pass",line
        if val.lower() in {"no","false","0","off","yes","true","1","on","full","strict","read-only"}:
            return "gap",line
        return "inconclusive",line
    usr=values.get("User")
    result=[row("SYS-01","inconclusive" if usr and (usr[0] is None or ":" in usr[0]) else user_status(usr[0] if usr else None),usr[1] if usr else None)]
    for rule,key,opts in (("SYS-02","NoNewPrivileges",{"yes","true","1","on"}),
                          ("SYS-03","PrivateTmp",{"yes","true","1","on"}),
                          ("SYS-04","ProtectSystem",{"full","strict"})):
        status,line=boolean(key,opts);result.append(row(rule,status,line))
    return result

def unique(pairs):
    out={}
    for k,v in pairs:
        if k in out:raise InputError("duplicate key")
        out[k]=v
    return out
def bad_const(_):raise InputError("invalid JSON")
def compose(text):
    # Supported representation: actual Compose JSON, no YAML evaluation,
    # merge/include/extends or variable interpolation. JSON is a Compose format.
    try:data=json.loads(text,object_pairs_hook=unique,parse_constant=bad_const)
    except (ValueError,RecursionError):raise InputError("invalid Compose JSON") from None
    return compose_data(data)

def compose_yaml(text):
    try:
        import yaml
        from yaml.tokens import AliasToken,AnchorToken,TagToken
    except ImportError:raise InputError("YAML dependency unavailable") from None
    try:
        # Refuse aliases, anchors and explicit tags, rather than expanding them.
        for token in yaml.scan(text):
            if isinstance(token,(AliasToken,AnchorToken,TagToken)):
                raise InputError("unsupported YAML syntax")
        class Loader(yaml.SafeLoader): pass
        def mapping(loader,node):
            pairs=[]
            for k,v in node.value:
                key=loader.construct_object(k,deep=True)
                if type(key) is not str or key=="<<":raise InputError("unsupported YAML key")
                pairs.append((key,loader.construct_object(v,deep=True)))
            return unique(pairs)
        def yaml_bool(loader,node):
            value=loader.construct_scalar(node)
            return True if value.lower()=="true" else False if value.lower()=="false" else value
        Loader.add_constructor("tag:yaml.org,2002:bool",yaml_bool)
        Loader.add_constructor("tag:yaml.org,2002:map",mapping)
        data=yaml.load(text,Loader=Loader)
    except (yaml.YAMLError,ValueError,TypeError,RecursionError):raise InputError("invalid Compose YAML") from None
    return compose_data(data)

def compose_data(data):
    if type(data) is not dict or type(data.get("services")) is not dict or not data["services"] or len(data["services"])>64:
        raise InputError("invalid services")
    result=[]
    for index,(name,service) in enumerate(sorted(data["services"].items()),1):
        if type(name) is not str or not NAME.fullmatch(name) or type(service) is not dict:
            raise InputError("invalid service")
        # Avoid emitting raw names: stable alias only. The trusted reviewer can
        # resolve service order lexicographically from their own inspected file.
        alias=f"service-{index}"
        if any(x in data for x in ("include",)) or any(x in service for x in ("extends",)):
            result.extend(row(k,"inconclusive",service=alias) for k in RULES["compose"]);continue
        def bool_check(key,good,default):
            v=service.get(key,default)
            return "pass" if v is good else "gap" if type(v) is bool else "inconclusive"
        cap=service.get("cap_drop",[])
        if type(cap) is not list or not all(type(x) is str and re.fullmatch(r"[A-Za-z0-9_]+",x) for x in cap):
            cs="inconclusive"
        else:cs="pass" if "ALL" in cap else "gap"
        result.extend((row("CMP-01",bool_check("privileged",False,False),service=alias),
                       row("CMP-02",bool_check("read_only",True,False),service=alias),
                       row("CMP-03",user_status(service.get("user"),"inconclusive"),service=alias),
                       row("CMP-04",cs,service=alias)))
    return result

PARSERS={"dockerfile":dockerfile,"systemd":systemd,"compose":compose,"compose-yaml":compose_yaml}
def inspect(path,kind):
    if kind not in PARSERS:raise InputError("unknown file kind")
    raw=read_selected(path)
    try:text=raw.decode("utf-8")
    except UnicodeError:raise InputError("invalid encoding") from None
    if "\x00" in text:raise InputError("invalid text")
    return {"kind":kind,"sha256":hashlib.sha256(raw).hexdigest(),
            "results":PARSERS[kind](text),"scope":"static_file_only_not_runtime"}
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--kind",choices=PARSERS,required=True);p.add_argument("file")
    args=p.parse_args()
    try:r=inspect(args.file,args.kind)
    except (OSError,ValueError,RecursionError,TypeError):
        print(json.dumps({"status":"inconclusive","reason":"unsupported or unreadable selected file"}));return 2
    print(json.dumps(r,indent=2))
    statuses={x["status"] for x in r["results"]}
    return 1 if "gap" in statuses else 2 if "inconclusive" in statuses else 0
if __name__=="__main__":sys.exit(main())
