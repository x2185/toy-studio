"""Offline repository checks. No installation or network activity."""
import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def require(ok, message):
    if not ok:
        raise ValueError(message)


def check_case(case):
    end = 0
    require(len(case["shots"]) == 5, "expected five shots")
    for start, stop, asset, fact, action, line in case["shots"]:
        require(start == end and stop > start, "timeline gap or overlap")
        require(asset in case["assets"] and line.strip(), "missing source or voiceover")
        if fact:
            require(case["facts"].get(fact) not in (None, "", "unconfirmed"), "unverified fact")
        if action:
            require(case["actions"].get(action) == asset, "missing action evidence")
        end = stop
    require(end == 30 and case["prompt"].strip(), "incomplete demo")


def verify(path, digest):
    require(path.is_file() and not path.is_symlink(), f"missing or linked: {path}")
    require(hashlib.sha256(path.read_bytes()).hexdigest() == digest, f"changed: {path}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--compare-installed", action="store_true")
    args = parser.parse_args()
    skills = read("catalog/skills.json")["skills"]
    profile = read("catalog/profiles.json")["planning"]
    deps = read("catalog/dependencies.json")
    require(len(profile) == len(skills) and set(profile) == set(skills), "profile mismatch")
    require(not set(deps).intersection(skills), "duplicate ownership")
    root = ROOT / "skills"
    expected = set()
    for name in profile:
        item = skills[name]
        require(name.isascii() and name.replace("-", "").isalnum(), "invalid name")
        require(item["version"] and set(item["requires"]) <= set(skills) | set(deps), "dependency mismatch")
        require(set(item["sha256"]) == {"SKILL.md", "agents/openai.yaml"}, "unexpected manifest")
        for rel, sha in item["sha256"].items():
            path = root / name / rel
            expected.add(path)
            verify(path, sha)
            if args.compare_installed:
                verify(Path.home() / ".codex/skills" / name / rel, sha)
        require("name: " + name in (root/name/"SKILL.md").read_text(encoding="utf-8").splitlines(), name)
    require(expected == {p for p in root.rglob("*") if p.is_file()}, "unlisted skill files")
    check_case(read("examples/demo-car/case.json"))
    print(f"OK: {len(skills)} skills, {len(expected)} files, {len(deps)} catalog entries, demo-car")


if __name__ == "__main__":
    main()
