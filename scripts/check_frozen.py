# SPDX-License-Identifier: Apache-2.0
"""Check that the output promised by the last release has not changed (GOVERNANCE.md).

    python scripts/check_frozen.py

Compares spec/ with the last release tag (the highest vX.Y.Z). Within a major version, from
1.0 on, every conformance case of that release must keep its input and its expected `reader`
and `dev` outputs, and spec_version and the defaults must stay the same. A case whose output
changes on purpose, such as a clear false positive fixed in a patch release, is listed in
spec/output-changes.json with the version that changes it and the reason; the check accepts
only listed changes. A new major version (2.0.0) may change anything.

Before 1.0 nothing is frozen, and the script only reports what changed. CI needs the tags,
so the checkout uses fetch-depth: 0.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CHANGES = ROOT / "spec" / "output-changes.json"
DEFAULTS = ("spec_version", "profiles", "levels", "dash_inline", "default_dash_inline")


def version(text: str) -> tuple:
    return tuple(int(x) for x in re.match(r"v?(\d+)\.(\d+)\.(\d+)", text).groups())


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=True).stdout


def key(case: dict) -> str:
    return json.dumps([case["input"], case.get("options", {})], ensure_ascii=False, sort_keys=True)


def cases(conformance: dict) -> dict:
    return {key(c): c for g in conformance["groups"] for c in g["cases"]}


def main() -> int:
    tags = [t for t in git("tag", "--list", "v*").split() if re.fullmatch(r"v\d+\.\d+\.\d+", t)]
    if not tags:
        print("check_frozen: no release tags (fetch with fetch-depth: 0)", file=sys.stderr)
        return 1
    tag = max(tags, key=version)
    base_v = version(tag)
    current_v = version(re.search(r'^version = "([^"]+)"', (ROOT / "pyproject.toml").read_text(), re.M).group(1))

    base_rules = json.loads(git("show", f"{tag}:spec/rules.json"))
    base = cases(json.loads(git("show", f"{tag}:spec/conformance.json")))
    now_rules = json.loads((ROOT / "spec" / "rules.json").read_text(encoding="utf-8"))
    now = cases(json.loads((ROOT / "spec" / "conformance.json").read_text(encoding="utf-8")))
    listed = {}
    if CHANGES.exists():
        for c in json.loads(CHANGES.read_text(encoding="utf-8"))["changes"]:
            if version(c["version"]) > base_v:
                listed[key(c)] = c

    problems = []
    for k in DEFAULTS:
        if base_rules.get(k) != now_rules.get(k):
            problems.append(f"{k} changed: {base_rules.get(k)!r} -> {now_rules.get(k)!r}")
    for k, old in base.items():
        new = now.get(k)
        if new is None:
            if k not in listed:
                problems.append(f"case removed: {old['input']!r}")
            continue
        for profile in ("reader", "dev"):
            if old[profile] != new[profile] and k not in listed:
                problems.append(f"{profile} output of {old['input']!r} changed: {old[profile]!r} -> {new[profile]!r}")

    frozen = base_v[0] >= 1 and current_v[0] <= base_v[0]
    if not problems:
        print(f"check_frozen: every case of {tag} keeps its output ({len(base)} cases, {len(now) - len(base)} added)")
        return 0
    for p in problems:
        print(f"check_frozen: {p}", file=sys.stderr)
    if not frozen:
        print(f"check_frozen: {tag} is before 1.0 or {'.'.join(map(str, current_v))} is a new major version, "
              "so these changes are allowed", file=sys.stderr)
        return 0
    print(f"check_frozen: {len(problems)} change(s) to the output promised by {tag}. Output changes need a new "
          "major version, or for a fix, an entry in spec/output-changes.json (see GOVERNANCE.md)", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
