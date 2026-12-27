# SPDX-License-Identifier: Apache-2.0
"""slopdam.stream: cleaning text as it streams gives the same result as clean() on the whole text."""
import asyncio
import json
import logging
import random
from pathlib import Path

import pytest

from slopdam.rules import LEVELS, PROFILES, Sanitizer
from slopdam.stream import StreamCleaner, aclean_stream, clean_stream

SPEC = Path(__file__).resolve().parent.parent / "spec" / "conformance.json"
INPUTS = [c["input"] for g in json.loads(SPEC.read_text(encoding="utf-8"))["groups"] for c in g["cases"]]
EDGES = ["", "  ", "\r", "⚠️ warn", "✅ ok", "```py", "---", "**bold**", "  indented — x", " "]


def pieces(text, rng):
    cuts = sorted(rng.sample(range(len(text) + 1), min(len(text) + 1, rng.randint(0, 6))))
    return [text[i:j] for i, j in zip([0] + cuts, cuts + [len(text)])]


@pytest.mark.parametrize("profile", PROFILES)
@pytest.mark.parametrize("level", LEVELS)
def test_every_conformance_input_split_anywhere(profile, level):
    san = Sanitizer(profile, level)
    rng = random.Random(f"{profile}{level}")
    for text in INPUTS:
        assert "".join(clean_stream([text], san)) == san.clean(text)
        for _ in range(5):
            assert "".join(clean_stream(pieces(text, rng), san)) == san.clean(text), text
        # one character at a time
        assert "".join(clean_stream(list(text), san)) == san.clean(text), text


@pytest.mark.parametrize("profile", PROFILES)
@pytest.mark.parametrize("levelno", [None, logging.ERROR])
def test_many_lines_split_anywhere(profile, levelno):
    san = Sanitizer(profile, "strong")
    rng = random.Random(profile)
    for _ in range(1500):
        sep = rng.choice(["\n", "\r\n", "\n\n", " "])
        text = sep.join(rng.choice(INPUTS + EDGES) for _ in range(rng.randint(1, 5)))
        assert "".join(clean_stream(pieces(text, rng), san, levelno)) == san.clean(text, levelno), text


def test_lines_come_out_when_they_end():
    c = StreamCleaner(profile="dev")
    assert c.feed("✅ Saved — 3 ") == ""
    assert c.feed("rows\n⚠️ disk") == "[OK] Saved - 3 rows"
    assert c.feed(" low\n   ") == "\ndisk low"  # not at the start of the text: no status tag, as in clean()
    assert c.feed("\n\n  next **step**") == ""
    assert c.close() == "\n  next step"
    assert c.close() == ""
    with pytest.raises(ValueError):
        c.feed("more")


def test_crlf_split_between_chunks():
    assert list(clean_stream(["a —", " b\r", "\nc"])) == ["a: b", "\nc"]


def test_options_and_errors():
    assert "".join(clean_stream(["Saved — ok"], profile="dev")) == "Saved - ok"
    assert "".join(clean_stream(["❌ failed\n"], profile="dev", levelno=logging.ERROR)) == "failed"
    with pytest.raises(TypeError):
        StreamCleaner(Sanitizer(), profile="dev")
    with pytest.raises(TypeError):
        StreamCleaner().feed(b"bytes")


def test_async():
    async def chunks():
        for piece in ["## Done", " — ok\n", "🎉 next"]:
            yield piece

    async def run():
        return [p async for p in aclean_stream(chunks())]

    assert asyncio.run(run()) == ["Done: ok", "\nnext"]
