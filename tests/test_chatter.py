# SPDX-License-Identifier: Apache-2.0
"""slopdam.chatter: the guard always runs; the model tests need `pip install "slopdam[chatter]"`."""
import builtins
import io
import sys

import pytest

from slopdam import chatter
from slopdam.chatter import DELETE, KEEP, UPPER, guard, rebuild, whole_words
from slopdam.cli import main


def pieces(text):
    """Word-ish pieces with offsets: runs of letters, then each other non-space character."""
    import re

    return [m.span() for m in re.finditer(r"\w+|[^\w\s]", text)]


def apply(text, deleted_words):
    offsets = pieces(text)
    labels = [DELETE if i < deleted_words else KEEP for i in range(len(offsets))]
    labels = whole_words(offsets, labels, text)
    return rebuild(text, offsets, guard(text, offsets, labels))


@pytest.mark.parametrize("text, n, want", [
    ("Great news! Deployed api", 3, "Deployed api"),
    ("Great news! Deployed api", 2, "Deployed api"),              # "!" belongs to the word "news!"
    ("Rolled back auth", 1, "Rolled back auth"),                    # must end in punctuation
    ("Great news!", 3, "Great news!"),                              # must leave something behind
    ("ERROR: disk full", 2, "ERROR: disk full"),                    # log level
    ("orders에서 테스트 실패", 1, "orders에서 테스트 실패"),            # Latin and Hangul mixed
    ("Saved 3 rows: done", 4, "Saved 3 rows: done"),                # digits
    ("さて、バックアップ完了", 2, "バックアップ完了"),                    # cut at full-width punctuation
    ("状態：OK", 2, "状態：OK"),                                     # a Japanese or Chinese span ending in "："
    ("Advertencia: memoria al 91%", 2, "Advertencia: memoria al 91%"),  # Spanish log level
    ("¡Excelente! Respaldo completado", 3, "Respaldo completado"),  # inverted exclamation mark
    ("Nivel: 315 pruebas fallaron", 2, "Nivel: 315 pruebas fallaron"),  # one Latin word and a colon: a label
    ("Source: orders", 2, "Source: orders"),
    ("Quick update: cache warmed", 3, "cache warmed"),               # two words and a colon: may be an opener
    ("Great, cache warmed", 2, "cache warmed"),                     # one word and a comma
])
def test_guard(text, n, want):
    assert apply(text, n) == want


def test_upper_only_right_after_the_deletion():
    text = "Heads up: cache warmed"
    offsets = pieces(text)
    assert rebuild(text, offsets, guard(text, offsets, [DELETE, DELETE, DELETE, UPPER, KEEP])) == "Cache warmed"
    assert rebuild(text, offsets, guard(text, offsets, [KEEP, KEEP, KEEP, KEEP, UPPER])) == text


def test_missing_extra_is_a_clear_error(monkeypatch, capsys):
    real = builtins.__import__

    def no_torch(name, *args, **kwargs):
        if name in ("torch", "transformers"):
            raise ImportError(name)
        return real(name, *args, **kwargs)

    chatter.tagger.cache_clear()
    monkeypatch.setattr(builtins, "__import__", no_torch)
    monkeypatch.setattr(sys, "stdin", io.StringIO("Great news! saved\n"))
    assert main(["clean", "--chatter"]) == 2
    assert 'pip install "slopdam[chatter]"' in capsys.readouterr().err
    with pytest.raises(ImportError, match="slopdam\\[chatter\\]"):
        chatter.strip(["Great news! saved"])


@pytest.fixture(scope="module")
def model():
    pytest.importorskip("torch")
    pytest.importorskip("transformers")
    chatter.tagger.cache_clear()
    return chatter.tagger()


def test_strip(model):
    lines = ["✅ Great news! **Deployed** api — 3 pods", "Finally block ran in auth", "", "状態：OK",
             "좋은 소식입니다! 배포 완료"]
    assert chatter.strip(lines) == ["Deployed api: 3 pods", "Finally block ran in auth", "", "状態：OK", "배포 완료"]


def test_cli_chatter(model, monkeypatch, capsys):
    monkeypatch.setattr(sys, "stdin", io.StringIO("Heads up: cache warmed for orders\nuser_id=42 saved\n"))
    assert main(["clean", "--chatter"]) == 0
    assert capsys.readouterr().out == "Cache warmed for orders\nuser_id=42 saved\n"


@pytest.mark.parametrize("line, message", [
    ('{"ts":"2026-03-02T10:11:12Z","level":"info","msg":"Great news! Saved 3 rows"}', "Great news! Saved 3 rows"),
    ('{"level": "warn", "message": "Heads up, disk at 91%", "shard": 4}', "Heads up, disk at 91%"),
    ('ts=2026-03-02T10:11:12Z level=info msg="Alright, 300 rows imported" user_id=7', "Alright, 300 rows imported"),
    ('2026-03-02 10:11:12 INFO  [main] c.e.OrderService - So, 12 orders shipped', "So, 12 orders shipped"),
    ('[2026-03-02 10:11:12] WARN: Well, the queue is full', "Well, the queue is full"),
    ('level=error errmsg="Sadly, upload failed" attempt=3', "Sadly, upload failed"),
    ('2026-03-02 10:11:12 W scheduler[811]: Okay, 2 jobs skipped', "Okay, 2 jobs skipped"),
    ('2026-03-02T10:11:12.123+09:00 ERROR 자, 업로드 실패', "자, 업로드 실패"),
    ('Great news! Saved 3 rows', None),
    ('{"msg":"Okay, say \\"hi\\""}', 'Okay, say \\"hi\\"'),  # raw text, escapes kept
    ('{"message":"b","msg":"a"}', None),               # the first match is not the msg the parser reads
    ('{"level":"info","note":"msg"}', None),
    ('{"broken": ', None),
    ('[1, 2, 3]', None),
    ('2026-03-02 10:11:12 INFO ', None),               # nothing after the prefix
])
def test_message_span(line, message):
    span = chatter.message_span(line)
    assert (line[span[0]:span[1]] if span else None) == message


def test_tagger_sees_only_the_message(monkeypatch):
    seen = []

    def fake_predict(model, tok, texts, device, batch):
        seen.extend(texts)
        return [t.replace("Great news! ", "") for t in texts]

    monkeypatch.setattr(chatter, "predict", fake_predict)
    t = chatter.ChatterTagger.__new__(chatter.ChatterTagger)
    t.model = t.tok = t.device = None
    lines = ['{"level":"info","msg":"Great news! Saved"}', "Great news! Saved", 'level=info msg="Great news! ok" n=1']
    assert t(lines) == ['{"level":"info","msg":"Saved"}', "Saved", 'level=info msg="ok" n=1']
    assert seen == ["Great news! Saved", "Great news! Saved", "Great news! ok"]
