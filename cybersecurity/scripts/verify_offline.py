#!/usr/bin/env python3
"""Run shipped Python suites with CPython audit-hook network guard.
This is a test observation layer, NOT a security sandbox or proof of no egress.
No external targets or arbitrary commands. Use actual isolated network policy for stronger assurance.
"""
import argparse
import importlib.util
import os
from pathlib import Path
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]
BLOCKED=frozenset({"socket.connect","socket.connect_ex","socket.bind","socket.getaddrinfo",
                   "socket.gethostbyname","socket.gethostbyaddr","socket.getnameinfo","socket.sendto"})

class Guard:
    def __init__(self):self.count=0
    def event(self,event,args):
        if event in BLOCKED:
            self.count+=1
            # Do not inspect or print argument values.
            raise RuntimeError("Network operation excluded from offline tests")

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--with-fastapi",action="store_true")
    p.add_argument("--with-config-yaml",action="store_true")
    a=p.parse_args()
    if a.with_fastapi and not all(importlib.util.find_spec(x) is not None for x in ("fastapi","starlette","pydantic","httpx")):
        print("Optional dependencies not available; not verified.");return 2
    if a.with_config_yaml and importlib.util.find_spec("yaml") is None:
        print("Optional YAML dependency unavailable; not verified.");return 2
    os.chdir(ROOT);sys.path.insert(0,str(ROOT))
    guard=Guard();sys.addaudithook(guard.event)
    loader=unittest.TestLoader()
    suites=[loader.discover("tests",pattern="test_*.py")]
    if a.with_fastapi:
        suites.append(loader.discover("optional_tests",pattern="test_fastapi*.py"))
    if a.with_config_yaml:
        # A separate loader avoids unittest discovery caching a different top-level.
        suites.append(unittest.TestLoader().discover("optional_tests",pattern="test_config_yaml.py"))
    result=unittest.TextTestRunner(verbosity=1).run(unittest.TestSuite(suites))
    print(f"Blocked network audit events: {guard.count}")
    print("Scope: observed CPython audit events within this test process only; subprocess/native/OS network not attested.")
    return int(not result.wasSuccessful() or guard.count!=0)
if __name__=="__main__":sys.exit(main())
