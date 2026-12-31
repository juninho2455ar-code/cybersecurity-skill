#!/usr/bin/env python3
"""Run only shipped synthetic laboratories and package checks; no project paths."""
import argparse
import importlib.util
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]

def plan(python, node, with_fastapi=False, with_config_yaml=False):
    commands = [
        ("Python package", [python, "-B", "-m", "unittest", "discover", "-s", "tests", "-v"], ROOT),
        ("Independent pilot", [python, "-B", "-m", "unittest", "-v"], ROOT/"examples/pilot"),
        ("Package structure", [python, "-B", "scripts/validate_package.py"], ROOT),
        ("Review gate sample (fictional)", [python, "-B", "scripts/review_gate.py", "templates/review-sample.json"], ROOT),
        ("Inventory sample (fictional)", [python, "-B", "scripts/check_inventory.py", "templates/inventory-web-sample.json"], ROOT),
        ("Effects sample (fictional)", [python,"-B","scripts/check_effect_map.py","templates/effect-map-sample.json"], ROOT),
        ("Review plan sample (fictional)", [python,"-B","scripts/verify_review_plan.py","templates/review-plan-sample.json","templates/review-sample.json"], ROOT),
        ("Runtime example metadata", [python,"-B","scripts/check_runtime_examples.py"], ROOT),
        ("Control and lab catalogs", [python,"-B","scripts/verify_catalogs.py"], ROOT),
        ("ASVS ID metadata index", [python,"-B","scripts/verify_asvs_index.py"], ROOT),
    ]
    if node:commands.append(("Node web policies", [node, "--test", "tests/web-policy.test.mjs", "tests/web-handler.test.mjs", "tests/node-financial-workflow.test.mjs", "tests/mongo-reservation-contract.test.mjs"], ROOT))
    if with_fastapi:commands.append(("Optional ASGI FastAPI", [python, "-B", "-m", "unittest", "discover", "-s", "optional_tests", "-p", "test_fastapi*.py", "-v"], ROOT))
    if with_config_yaml:commands.append(("Optional config YAML", [python, "-B", "-m", "unittest", "discover", "-s", "optional_tests", "-p", "test_config_yaml.py", "-v"], ROOT))
    return commands

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--with-fastapi",action="store_true",help="run optional ASGI tests if dependencies already installed")
    p.add_argument("--with-config-yaml",action="store_true",help="run optional YAML config tests if PyYAML already installed")
    args=p.parse_args()
    node=shutil.which("node")
    if args.with_fastapi and not all(importlib.util.find_spec(p) is not None for p in ("fastapi","starlette","pydantic","httpx")):
        print("Optional ASGI dependencies unavailable; explicitly requested validation not executed.")
        return 2
    if args.with_config_yaml and importlib.util.find_spec("yaml") is None:
        print("Optional YAML dependency unavailable; explicitly requested validation not executed.");return 2
    # Only built-in examples. A local command execution runtime is required.
    # Avoid propagating service credentials or user PYTHONPATH into children's env.
    env={"PATH":os.defpath,"PYTHONDONTWRITEBYTECODE":"1","LANG":"C.UTF-8"}
    if os.name=="nt":
        print("Unsupported: package uses POSIX file fixtures")
        return 2
    failed=0
    for title,cmd,cwd in plan(sys.executable,node,args.with_fastapi,args.with_config_yaml):
        print(f"\n=== {title} ===",flush=True)
        try:
            result=subprocess.run(cmd,cwd=cwd,env=env,timeout=120,stdin=subprocess.DEVNULL,check=False)
            failed+=int(result.returncode!=0)
        except (subprocess.TimeoutExpired,OSError):
            print("Verification unavailable or timed out.")
            failed+=1
    if not node:
        print("Node.js unavailable; cache policy not verified in this run.")
        return 2 if not failed else 1
    print(f"\nValidation groups failed: {failed}. Scope: packaged synthetic examples only.")
    return int(bool(failed))

if __name__=="__main__":
    sys.exit(main())
