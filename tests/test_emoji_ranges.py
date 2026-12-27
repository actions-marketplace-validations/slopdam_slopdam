# SPDX-License-Identifier: Apache-2.0
"""The emoji table matches Unicode's emoji-data.txt (scripts/emoji_ranges.py)."""
import re
import sys
from pathlib import Path

import pytest

from slopdam import rules

SCRIPTS = Path(__file__).resolve().parent.parent / "scripts"
if not (SCRIPTS / "data" / "emoji-data.txt").exists():
    pytest.skip("scripts/data is not in this checkout", allow_module_level=True)
sys.path.insert(0, str(SCRIPTS))
import emoji_ranges  # noqa: E402

PICTOGRAPH = re.compile("[" + rules._EMOJI_BASE + "]")


def test_every_pictograph_is_covered_except_text_symbols():
    missing = [hex(c) for c in emoji_ranges.load("Extended_Pictographic")
               if c not in emoji_ranges.TEXT_SYMBOLS and not PICTOGRAPH.fullmatch(chr(c))]
    assert not missing


def test_text_symbols_are_kept():
    assert not [hex(c) for c in emoji_ranges.TEXT_SYMBOLS if PICTOGRAPH.fullmatch(chr(c))]
    assert rules.Sanitizer().clean("© 2026 Acme™, licensed ®") == "© 2026 Acme™, licensed ®"


def test_table_is_generated_from_this_file():
    text = (Path(rules.__file__)).read_text(encoding="utf-8")
    assert emoji_ranges.python_source() in text
