# SPDX-License-Identifier: Apache-2.0
"""slopdam fix --verify: a fix may change the text inside string literals and nothing else."""
import textwrap

import pytest

from slopdam import Sanitizer, cli
from slopdam.cli import main
from slopdam.fixer import fix_source, verify_fix

SOURCE = textwrap.dedent('''\
    import logging

    log = logging.getLogger(__name__)


    def run(n, x, y):
        """Docstring — untouched."""
        log.info("✅ Saved — %s rows", n)  # note — keep
        print(f"Done — {x!r:>4} {{ok}} 🎉 {y}")
        log.warning("**Careful**: " + str(n) + " — left")
        return r"raw — kept" if n else b"bytes"
''')


@pytest.fixture(scope="module")
def fixed():
    new, _ = fix_source(SOURCE, Sanitizer())
    assert new != SOURCE
    return new


def test_a_real_fix_passes(fixed):
    assert verify_fix(SOURCE, fixed) is None
    assert verify_fix(SOURCE, SOURCE) is None
    new, _ = fix_source(SOURCE, Sanitizer("dev"), scope="strings")
    assert new != SOURCE and verify_fix(SOURCE, new) is None


@pytest.mark.parametrize("old, new, reason", [
    ("# note — keep", "# note: keep", "COMMENT"),
    ("rows\", n)", "rows\", m)", "syntax tree"),
    ("log.info(", "log.info( ", "whitespace"),
    ("{x!r:>4}", "{x!r:>5}", "syntax tree"),
    ("{x!r", "{x!s", "syntax tree"),
    ("{y}", "{z}", "syntax tree"),
    ('"Saved', 'b"Saved', "syntax tree"),
    ('"Saved', 'r"Saved', "STRING"),
    ("    return", "\treturn", "parse"),
    ("return r", "return  r", "whitespace"),
    ("logging\n\nlog", "logging\nlog", "token"),
    ("(n, x, y)", "(n, x, y", "parse"),
])
def test_a_bad_fix_is_refused(fixed, old, new, reason):
    assert fixed.count(old) == 1
    found = verify_fix(SOURCE, fixed.replace(old, new))
    assert found is not None and reason in found, found


def test_fix_verify_writes_good_files(tmp_path, capsys):
    good = tmp_path / "good.py"
    good.write_text(SOURCE, encoding="utf-8")
    assert main(["fix", "--verify", str(good)]) == 0
    assert "Saved: %s rows" in good.read_text(encoding="utf-8")


def test_fix_verify_refuses_bad_files(tmp_path, capsys, monkeypatch):
    def bad_fix(source, sanitizer, scope="log-calls"):
        return source.replace("# note — keep", "# note: keep").replace("✅ ", ""), []

    monkeypatch.setattr(cli, "fix_source", bad_fix)
    path = tmp_path / "app.py"
    path.write_text(SOURCE, encoding="utf-8")
    assert main(["fix", "--verify", str(path)]) == 3
    assert path.read_text(encoding="utf-8") == SOURCE
    err = capsys.readouterr().err
    assert f"{path}: not fixed, a COMMENT outside string literals changed" in err
    assert "1 file(s) refused by --verify" in err
    assert main(["fix", "--verify", "--diff", str(path)]) == 3
    assert capsys.readouterr().out == ""
    assert main(["fix", str(path)]) == 0  # without --verify the fix is written
    assert "# note: keep" in path.read_text(encoding="utf-8")
