# SPDX-License-Identifier: Apache-2.0
"""``slopdam report``: how many traces a codebase has per 1,000 lines, by rule and by folder.

It counts findings that slopdam can name. It gives no score, weights or grades: whether code or
text is correct or good is for tests, review and other linters.
"""
from __future__ import annotations

import os
from collections import Counter
from typing import Dict, Iterable, List, Tuple

PER = 1000


def _rate(findings: int, lines: int) -> float:
    return round(findings * PER / lines, 2) if lines else 0.0


def folder_of(path: str, depth: int) -> str:
    """The folder a file is counted under: its directory, relative when inside the working directory,
    cut to ``depth`` parts ("." for files at the top)."""
    try:
        rel = os.path.relpath(path)
    except ValueError:  # another drive on Windows
        rel = path
    if rel.startswith(".."):
        rel = os.path.normpath(path)
    parts = [p for p in os.path.dirname(rel).replace(os.sep, "/").split("/") if p and p != "."]
    if depth > 0:
        parts = parts[:depth]
    return "/".join(parts) or "."


def build(scanned: Iterable[Tuple[str, int]], findings: Iterable[Tuple[str, str]], depth: int = 2,
          settings: Dict[str, str] = None) -> dict:
    """``scanned``: (path, lines) of every file read; ``findings``: (path, rule ID) of every finding."""
    scanned = list(scanned)
    findings = list(findings)
    folders: Dict[str, Dict[str, int]] = {}
    where = {}
    for path, lines in scanned:
        key = where[path] = folder_of(path, depth)
        f = folders.setdefault(key, {"files": 0, "lines": 0, "findings": 0})
        f["files"] += 1
        f["lines"] += lines
    for path, _ in findings:
        folders[where[path]]["findings"] += 1
    lines = sum(n for _, n in scanned)
    rules = Counter(rule for _, rule in findings)
    return {
        "settings": dict(settings or {}),
        "files": len(scanned),
        "lines": lines,
        "findings": len(findings),
        "per_1000_lines": _rate(len(findings), lines),
        "by_rule": [{"rule": r, "findings": n, "per_1000_lines": _rate(n, lines)}
                    for r, n in sorted(rules.items(), key=lambda kv: (-kv[1], kv[0]))],
        "by_folder": [{"folder": k, **v, "per_1000_lines": _rate(v["findings"], v["lines"])}
                      for k, v in sorted(folders.items())],
    }


def _n(x) -> str:
    return f"{x:,}" if isinstance(x, int) else f"{x:,.2f}"


def _headline(r: dict) -> str:
    return (f"{_n(r['files'])} file(s), {_n(r['lines'])} lines, {_n(r['findings'])} finding(s), "
            f"{_n(r['per_1000_lines'])} per 1,000 lines")


def _settings(r: dict) -> str:
    return " ".join(f"{k}={v}" for k, v in r["settings"].items())


def to_text(r: dict) -> str:
    out = [f"slopdam report: {_headline(r)}"]
    if r["settings"]:
        out.append(_settings(r))

    def table(title: str, head: List[str], rows: List[List[str]]) -> None:
        if not rows:
            return
        widths = [max(len(x) for x in col) for col in zip(head, *rows)]
        out.extend(["", title])
        for row in [head, *rows]:
            out.append("  " + "  ".join(c.ljust(w) if i == 0 else c.rjust(w) for i, (c, w) in enumerate(zip(row, widths))).rstrip())

    table("By rule", ["rule", "findings", "per 1,000"],
          [[x["rule"], _n(x["findings"]), _n(x["per_1000_lines"])] for x in r["by_rule"]])
    table("By folder", ["folder", "files", "lines", "findings", "per 1,000"],
          [[x["folder"], _n(x["files"]), _n(x["lines"]), _n(x["findings"]), _n(x["per_1000_lines"])] for x in r["by_folder"]])
    return "\n".join(out) + "\n"


def _cell(s: str) -> str:
    return s.replace("|", "\\|")


def to_markdown(r: dict) -> str:
    out = ["## slopdam report", "", _headline(r) + "."]
    if r["settings"]:
        out += ["", "Settings: " + ", ".join(f"`{k}={v}`" for k, v in r["settings"].items())]
    if r["by_rule"]:
        out += ["", "| Rule | Findings | Per 1,000 lines |", "| --- | ---: | ---: |"]
        out += [f"| `{x['rule']}` | {_n(x['findings'])} | {_n(x['per_1000_lines'])} |" for x in r["by_rule"]]
    if r["by_folder"]:
        out += ["", "| Folder | Files | Lines | Findings | Per 1,000 lines |", "| --- | ---: | ---: | ---: | ---: |"]
        out += [f"| `{_cell(x['folder'])}` | {_n(x['files'])} | {_n(x['lines'])} | {_n(x['findings'])} | {_n(x['per_1000_lines'])} |"
                for x in r["by_folder"]]
    out += ["", "Counts of findings slopdam can name, not a quality score."]
    return "\n".join(out) + "\n"
