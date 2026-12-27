# SPDX-License-Identifier: Apache-2.0
"""slopdam report: counts per 1,000 lines, by rule and by folder, in text, JSON and Markdown."""
import io
import json
import os

import pytest

from slopdam.cli import main
from slopdam.report import build, folder_of, to_markdown, to_text


@pytest.fixture
def project(tmp_path, monkeypatch):
    (tmp_path / "src" / "api").mkdir(parents=True)
    (tmp_path / "src" / "jobs").mkdir()
    (tmp_path / "src" / "api" / "users.py").write_text(
        'import logging\nlog = logging.getLogger()\nlog.info("✅ Saved — done")\nx = "— not a log"\n', encoding="utf-8")
    (tmp_path / "src" / "jobs" / "sync.js").write_text('console.log("Synced **3** rows");\n' + "const a = 1;\n" * 5, encoding="utf-8")
    (tmp_path / "main.py").write_text('print("ok")\n', encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    return tmp_path


def run(capsys, *args):
    assert main(["report", *args]) == 0  # counts, never fails
    return capsys.readouterr().out


def test_json(project, capsys):
    r = json.loads(run(capsys, "--format", "json", "."))
    assert (r["files"], r["lines"], r["findings"]) == (3, 11, 3)
    assert r["per_1000_lines"] == round(3000 / 11, 2)
    assert r["settings"] == {"profile": "reader", "level": "basic", "scope": "log-calls"}
    assert [(x["rule"], x["findings"]) for x in r["by_rule"]] == [("dash.run", 1), ("emoji.pictograph", 1), ("md.emphasis", 1)]
    assert [(x["folder"], x["files"], x["lines"], x["findings"]) for x in r["by_folder"]] == [
        (".", 1, 1, 0), ("src/api", 1, 4, 2), ("src/jobs", 1, 6, 1)]


def test_depth_and_scope(project, capsys):
    r = json.loads(run(capsys, "--format", "json", "--depth", "1", "--scope", "all", "src"))
    assert [(x["folder"], x["findings"]) for x in r["by_folder"]] == [("src", 4)]
    assert r["settings"]["scope"] == "all"


def test_text(project, capsys):
    out = run(capsys, ".")
    assert out.startswith("slopdam report: 3 file(s), 11 lines, 3 finding(s), 272.73 per 1,000 lines\n")
    assert "By rule" in out and "  src/api" in out
    assert "score" not in out.lower()


def test_markdown(project, capsys):
    out = run(capsys, "--format", "markdown", ".")
    assert out.startswith("## slopdam report\n")
    assert "| `dash.run` | 1 | 90.91 |" in out
    assert "| `src/api` | 1 | 4 | 2 | 500.00 |" in out
    assert out.rstrip().endswith("not a quality score.")


def test_stdin(capsys, monkeypatch):
    monkeypatch.setattr("sys.stdin", io.StringIO("Saved — ok\nfine\n"))
    r = json.loads(run(capsys, "--format", "json", "-"))
    assert (r["files"], r["lines"], r["findings"]) == (1, 2, 1)


def test_nothing_found(tmp_path, capsys):
    r = build([], [])
    assert r["per_1000_lines"] == 0.0 and r["by_rule"] == [] and r["by_folder"] == []
    assert "slopdam report: 0 file(s), 0 lines" in to_text(r)
    assert "| Rule |" not in to_markdown(r)


def test_folder_of(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    assert folder_of("a/b/c/d.py", 2) == "a/b"
    assert folder_of("a/b/c/d.py", 0) == "a/b/c"
    assert folder_of("d.py", 2) == "."
    assert folder_of(os.path.join(str(tmp_path), "x", "y.py"), 2) == "x"
    assert folder_of("./a/|b/c.py", 2) == "a/|b"
    assert "\\|" in to_markdown(build([("a/|b/c.py", 1)], []))
