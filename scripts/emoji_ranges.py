# SPDX-License-Identifier: Apache-2.0
"""The characters `emoji.pictograph` removes, built from Unicode's emoji-data.txt.

scripts/gen_spec.py writes the result into src/slopdam/rules.py (between the BEGIN and END
lines of _EMOJI_BASE) and checks it in CI, so the table cannot drift from Unicode.

The set is:

- every Extended_Pictographic code point, including the ones Unicode reserves for future
  emoji, except TEXT_SYMBOLS: signs and arrows that logs use as text
- every code point of SYMBOL_BLOCKS: blocks of dingbats, shapes and symbols that chat-style
  output uses as icons (check marks, stars, ballot boxes, triangles) although most of them are
  not emoji in Unicode
- Emoji_Component code points outside ASCII (regional indicators, skin tones, hair styles,
  tags), and the joiners U+200D, U+20E3 and U+FE0F, which rules.py keeps in _EMOJI_JOINERS

scripts/data/emoji-data.txt is Unicode's file, unchanged, under the Unicode License V3 (see
THIRD_PARTY_NOTICES.md). To move to a new Unicode version, replace it and run gen_spec.py.
"""
from __future__ import annotations

from pathlib import Path

DATA = Path(__file__).resolve().parent / "data" / "emoji-data.txt"

# Extended_Pictographic code points that stay: they are text in logs, and arrows are punct.arrow's.
TEXT_SYMBOLS = {
    0x00A9: "COPYRIGHT SIGN",
    0x00AE: "REGISTERED SIGN",
    0x2122: "TRADE MARK SIGN",
    **{c: "arrow" for c in [*range(0x2194, 0x219A), 0x21A9, 0x21AA, 0x2934, 0x2935]},
}

SYMBOL_BLOCKS = [
    (0x2300, 0x23FF, "Miscellaneous Technical"),
    (0x25A0, 0x25FF, "Geometric Shapes"),
    (0x2600, 0x26FF, "Miscellaneous Symbols"),
    (0x2700, 0x27BF, "Dingbats"),
    (0x2B00, 0x2BFF, "Miscellaneous Symbols and Arrows"),
    (0x1F000, 0x1FAFF, "Mahjong Tiles to Symbols and Pictographs Extended-A"),
]

JOINERS = (0x200D, 0x20E3, 0xFE0F)


def load(prop: str, path: Path = DATA) -> set:
    found = set()
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.split("#", 1)[0].strip()
        if not line:
            continue
        cps, name = (x.strip() for x in line.split(";"))
        if name == prop:
            a, _, b = cps.partition("..")
            found.update(range(int(a, 16), int(b or a, 16) + 1))
    return found


def unicode_version(path: Path = DATA) -> str:
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("# Version:"):
            return line.split(":", 1)[1].strip()
    raise ValueError(f"{path}: no Version line")


def base_set(path: Path = DATA) -> set:
    chars = load("Extended_Pictographic", path) - set(TEXT_SYMBOLS)
    for a, b, _ in SYMBOL_BLOCKS:
        chars.update(range(a, b + 1))
    chars |= {c for c in load("Emoji_Component", path) if c > 0x7F}
    return chars - set(JOINERS)


def ranges(chars: set) -> list:
    out = []
    for c in sorted(chars):
        if out and out[-1][1] == c - 1:
            out[-1][1] = c
        else:
            out.append([c, c])
    return out


def _esc(c: int) -> str:
    return f"\\u{c:04X}" if c <= 0xFFFF else f"\\U{c:08X}"


def python_source(path: Path = DATA) -> str:
    """The lines of rules.py between BEGIN and END: _EMOJI_BASE as a character-class body."""
    parts = [_esc(a) if a == b else f"{_esc(a)}-{_esc(b)}" for a, b in ranges(base_set(path))]
    lines, line = [], ""
    for p in parts:
        if len(line) + len(p) > 80:
            lines.append(line)
            line = ""
        line += p
    lines.append(line)
    body = "\n".join(f'    "{x}"' for x in lines)
    return f"# Unicode {unicode_version(path)}\n_EMOJI_BASE = (\n{body}\n)\n"
