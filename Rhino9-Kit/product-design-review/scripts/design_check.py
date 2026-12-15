"""Read-only checks. Does not start Rhino, install packages or change Codex."""
import argparse
import importlib
import json
import os
from pathlib import Path
import shutil
import sys


def step_check():
    failures = []
    for module in ("numpy", "scipy", "OCP", "step_box", "step_carton_export", "step_pack"):
        try:
            importlib.import_module(module)
        except (ImportError, OSError, RuntimeError) as exc:
            failures.append({"module":module, "reason":str(exc)})
    return {"ready":not failures, "errors":failures}


def connection(config):
    if not config.exists():
        return "no-config"
    try:
        import tomllib
    except ImportError:
        return "use-python-3.11-or-newer"
    try:
        with config.open("rb") as src:
            entry = tomllib.load(src).get("mcp_servers",{}).get("rhino")
    except (OSError, ValueError, AttributeError):
        return "cannot-read-config"
    if not entry:
        return "not-registered"
    if not isinstance(entry,dict):
        return "review-existing-entry"
    if not entry.get("enabled",True):
        return "disabled"
    command = entry.get("command")
    args = entry.get("args",[])
    if not isinstance(command,str) or not isinstance(args,list):
        return "review-existing-entry"
    if Path(command).stem.lower() != "rhino-mcp-router":
        return "review-existing-entry"
    versions = [args[i+1] for i,v in enumerate(args[:-1]) if v=="--default-version"]
    if versions != ["9"]:
        return "review-version"
    if not shutil.which(command):
        return "router-not-found"
    return "configured-not-live-verified"


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument("--step",action="store_true")
    args = cli.parse_args()
    home = Path(os.getenv("CODEX_HOME") or Path.home()/".codex")
    result = dict(python=sys.version.split()[0],codex_cli=bool(shutil.which("codex")),
                  rhino_config=connection(home/"config.toml"),live_verified=False)
    if args.step:
        result["step"]=step_check()
    print(json.dumps(result))
    if args.step and not result["step"]["ready"]:
        raise SystemExit(2)


if __name__=="__main__":
    main()
