#!/usr/bin/env python3
"""Inventory explicitly selected local source files without executing code.

Python AST and hashes only; other supported languages receive a manual-review inventory, not an AST claim. No imports from the project, source excerpts, literals,
secrets, network, vulnerability probing, or recursive discovery. Decorator
heuristics are review leads, not a complete router inventory.
"""
import argparse,ast,hashlib,json,sys
from pathlib import Path,PurePosixPath
if __package__:
    from .inspect_config_files import read_selected,InputError
else:
    from inspect_config_files import read_selected,InputError
ROUTE={"route","get","post","put","patch","delete","head","options","websocket","api_route"}
MAX_FILES=1000
SOURCE_EXT=frozenset((".py",".js",".mjs",".cjs",".ts",".tsx",".jsx",".go",".java",".cs",".rb",".php",".rs",".kt",".swift",".c",".cpp",".html",".vue",".svelte",".sql"))
def normalized(name):
    if type(name) is not str or len(name)>200:raise InputError("invalid relative path")
    p=PurePosixPath(name)
    if p.is_absolute() or ".." in p.parts or p.as_posix()!=name or name.startswith(".") or p.suffix.lower() not in SOURCE_EXT:
        raise InputError("invalid relative source path")
    return name
def suffix(node):
    if isinstance(node,ast.Call):node=node.func
    if isinstance(node,ast.Attribute):return node.attr
    if isinstance(node,ast.Name):return node.id
    return ""
def analyze(data,path):
    digest=hashlib.sha256(data).hexdigest()
    try:text=data.decode("utf-8")
    except UnicodeError:return {"path":path,"sha256":digest,"status":"unparsed","symbols":[]}
    if "\x00" in text:return {"path":path,"sha256":digest,"status":"unparsed","symbols":[]}
    if PurePosixPath(path).suffix.lower()!=".py":
        return {"path":path,"sha256":digest,"status":"manual_inventory","line_count":len(text.splitlines()),"symbols":[]}
    try:tree=ast.parse(text,filename="<selected-source>")
    except (SyntaxError,UnicodeError,ValueError,RecursionError):
        return {"path":path,"sha256":digest,"status":"unparsed","symbols":[]}
    symbols=[]
    for node in ast.walk(tree):
        if isinstance(node,(ast.FunctionDef,ast.AsyncFunctionDef,ast.ClassDef)):
            decorators=getattr(node,"decorator_list",[])
            hints=sorted({suffix(x) for x in decorators}&ROUTE)
            symbols.append({"symbol":node.name,"line":node.lineno,"end_line":node.end_lineno,
                            "kind":"class" if isinstance(node,ast.ClassDef) else "async_function" if isinstance(node,ast.AsyncFunctionDef) else "function",
                            "route_hints":hints})
    return {"path":path,"sha256":digest,"status":"parsed","symbols":sorted(symbols,key=lambda r:r["line"])}
def inventory(root,paths,version_ref=None,scope_ref=None):
    if type(paths) is not list or not 1<=len(paths)<=MAX_FILES or len(set(paths))!=len(paths):
        raise InputError("invalid file selection")
    root=Path(root).absolute()
    if not root.is_dir() or any(p.is_symlink() for p in (root,*root.parents)):
        raise InputError("invalid root")
    records=[]
    for name in paths:
        name=normalized(name)
        p=root/name
        if not p.resolve().is_relative_to(root.resolve()):raise InputError("invalid source boundary")
        try:records.append(analyze(read_selected(p),name))
        except (OSError,ValueError,RecursionError):
            records.append({"path":name,"sha256":None,"status":"unreadable","symbols":[]})
    return {"version_ref":version_ref,"scope_ref":scope_ref,"files":[dict(r,source_kind="application_source") for r in records],"summary":{"selected":len(records),"parsed":sum(x["status"]=="parsed" for x in records),"manual_inventory":sum(x["status"]=="manual_inventory" for x in records),
             "symbols":sum(len(x["symbols"]) for x in records),
             "route_hints":sum(bool(s["route_hints"]) for x in records for s in x["symbols"])},
             "limitation":"Python AST plus non-Python file/hash inventory for manual review, not full routing, reachability, authorization or vulnerability analysis. No code executed."}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--root",required=True);p.add_argument("--version-ref",required=True);p.add_argument("--scope-ref",required=True);p.add_argument("files",nargs="+");a=p.parse_args()
    try:r=inventory(a.root,a.files,a.version_ref,a.scope_ref)
    except (ValueError,OSError,RecursionError,TypeError):
        print('{"status":"invalid selection"}');return 2
    print(json.dumps(r,indent=2));return 0 if all(x["status"] in ("parsed","manual_inventory") for x in r["files"]) else 2
if __name__=="__main__":sys.exit(main())
