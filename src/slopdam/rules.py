# SPDX-License-Identifier: Apache-2.0
"""Rule definitions and the sanitizer engine.

Detection is shared by every profile; only the action differs:

    reader  (default) plain Korean for end users
    dev               grep/parse friendly output for developers and log pipelines

An action is a replacement string, a callable ``(match, ctx) -> str``, or ``None``
(report only, used by the linter). A rule whose ``actions`` has no entry for a
profile is inactive in that profile. See docs/RULES.md for the rule list.
"""
from __future__ import annotations

import logging
import re
from dataclasses import dataclass, field
from typing import Callable, Dict, Iterable, Optional, Union

PROFILES = ("reader", "dev")
LEVELS = ("basic", "strong", "strict")
DASH_INLINE = {"comma": ", ", "colon": ": ", "hyphen": " - ", "space": " "}

Action = Union[str, Callable[["re.Match[str]", "Context"], str], None]


@dataclass(frozen=True)
class Context:
    profile: str
    dash_inline: str
    levelno: Optional[int] = None


@dataclass(frozen=True)
class Rule:
    id: str
    level: str
    pattern: "re.Pattern[str]"
    actions: Dict[str, Action]
    description: str
    ascii: bool = False  # can match pure-ASCII text (kept on the fast path)

    def active(self, profile: str, level: str) -> bool:
        return profile in self.actions and LEVELS.index(self.level) <= LEVELS.index(level)


@dataclass(frozen=True)
class Finding:
    rule_id: str
    description: str
    start: int
    end: int
    text: str
    fix: Optional[str] = field(default=None)


def _both(action: Action) -> Dict[str, Action]:
    return {"reader": action, "dev": action}


# Protected spans are swapped for one private-use character each and restored at the end.
_PUA = 0xF0000
_PUA_RE = re.compile("[\U000F0000-\U000FFFFD]")
_PROTECT = re.compile(
    r"(?P<url>https?://[^\s<>\"'`]+)"
    r"|`(?P<code>[^`\n]+)`"
    # key=value is data, except the human-readable message of a logfmt line (msg=, message=, error=).
    r"|(?<=\w=)(?<!msg=)(?<!message=)(?<!error=)(?P<kv>\"[^\"\n]*\"|'[^'\n]*'|[^\s,;)]+)"
    r"|(?<![\w/])(?P<path>(?:~|\.{1,2})?/[^\s\"'`,;)]+)"
    r"|(?P<pua>[\U000F0000-\U000FFFFD])"  # input that already uses the placeholder range
)

# --- dash family -------------------------------------------------------------
HYPHENS = "‐‑−﹣－"
DASHES = "‒–—―⸺⸻﹘︱︲⹀"
EU = "ㅡￚᅳ"  # ㅡ, halfwidth ㅡ, conjoining jungseong ㅡ (NFKC target of ㅡ)
LINES = "─━┄-┋╌-╏═⎯⏤➖"
# Table borders: a dash run that touches one of these is part of a table, not a separator.
TABLE_EDGES = "+|│┃║┆┇┊┋┌┐└┘├┤┬┴┼╔╗╚╝╠╣╦╩╬╒╓╕╖╘╙╛╜╞╟╡╢╤╥╧╨╪╫╭╮╯╰"
CHOSEONG = "ᄀ-ᅟꥠ-ꥼ"  # Hangul leading consonants (jamo and extended-A), for old-style syllables
HAN_KANA = "぀-ヿ㐀-䶿一-鿿豈-﫿ｦ-ﾟ"  # kana and CJK ideographs
_CHOSEONG = re.compile(f"[{CHOSEONG}]")
# Characters next to a dash that still count as part of the words around it: brackets,
# % and quotes, so 'A — "B"' becomes 'A: "B"' and not 'A"B"'.
_OPENERS, _CLOSERS = "([{\"'“‘", ")]}%\"'”’"
# After a digit, a short identifier with a number ("H5", "v3", "Q4") ends a range just as a digit does.
DASH_RANGE_AFTER = "[A-Za-z]{1,3}[0-9]"
# Punctuation that takes no space before it: a dash removed before one of these leaves no gap.
DASH_TIGHT_BEFORE = ",.;:!?)]}%…、，。！？：；）」』"
_ID_AFTER = re.compile(DASH_RANGE_AFTER)


def _wordish(c: str, extra: str) -> bool:
    return c.isalnum() or c in extra or bool(_PUA_RE.match(c))


def _dash_run(m: "re.Match[str]", ctx: Context) -> str:
    s, (start, end) = m.string, m.span()
    lead, run = m.group(1), m.group(2)
    if run[0] == "ᅳ" and start + len(lead) > 0 and _CHOSEONG.match(s[start + len(lead) - 1]):
        return m.group(0)  # part of a composed old-style syllable
    prev = s[start - 1] if start else "\n"
    nxt = s[end] if end < len(s) else "\n"
    inner = _wordish(prev, _CLOSERS) and _wordish(nxt, _OPENERS)
    # When the dash goes, the text on either side must not run together ("Status: — pending" is
    # "Status: pending", not "Status:pending"): keep one space if there was one and text follows.
    gap = " " if ((lead or m.group(3)) and not prev.isspace() and not nxt.isspace()
                  and prev not in _OPENERS and nxt not in DASH_TIGHT_BEFORE) else ""
    if len(run) >= 2:  # separator or emoticon: ㅡㅡ, ──, ——
        return " " if inner else gap
    if prev.isdigit() and (nxt.isdigit() or _ID_AFTER.match(s, end)):  # 1–2, H1–H5, v1–v3
        return "~" if ctx.profile == "reader" else "-"
    head = s[s.rfind("\n", 0, start) + 1 : start]
    if not head.strip() and m.group(3):  # list marker at line start
        return lead + "- "
    if inner:
        return ctx.dash_inline if ctx.profile == "reader" else " - "
    # An empty cell: after column padding (two spaces or a tab), a table bar or a format placeholder,
    # and before the end of the line, a bar or a tab ("{name:<15} –", "| – |"). It means "no value",
    # so it stays, in ASCII. A dash hanging off a sentence ("완료 ㅡ") still goes.
    cell = len(lead) >= 2 or "\t" in lead or prev in "|}"
    if lead and cell and head.strip() and (nxt in "\n|" or "\t" in m.group(3)):
        return lead + "-" + m.group(3)
    return gap


# --- emoji (section 5) ----------------------------------------------------------
# The pictographs, symbols and emoji components that emoji.pictograph removes. Generated from
# Unicode's emoji-data.txt by scripts/gen_spec.py (see scripts/emoji_ranges.py); do not edit.
# BEGIN emoji ranges
# Unicode 17.0
_EMOJI_BASE = (
    "\u203C\u2049\u2139\u2300-\u23FF\u24C2\u25A0-\u27BF\u2B00-\u2BFF\u3030\u303D"
    "\u3297\u3299\U0001F000-\U0001FAFF\U0001FC00-\U0001FFFD\U000E0020-\U000E007F"
)
# END emoji ranges
_EMOJI_JOINERS = "\uFE0F\u20E3\u200D"  # variation selector 16, keycap, zero-width joiner
_EMOJI_CLASS = _EMOJI_BASE + _EMOJI_JOINERS
_STATUS = {
    "[OK]": "✅✔☑\U0001F7E2\U0001F197",
    "[FAIL]": "❌✖\U0001F534⛔\U0001F6AB❎",
    "[WARN]": "⚠\U0001F7E1\U0001F6A8",
}
_STATUS_OF = {c: tag for tag, chars in _STATUS.items() for c in chars}
_REDUNDANT = {"[FAIL]": logging.ERROR, "[WARN]": logging.WARNING}


def _status_tag(m: "re.Match[str]", ctx: Context) -> str:
    tag = _STATUS_OF[m.group(1)]
    if ctx.levelno is not None and ctx.levelno >= _REDUNDANT.get(tag, logging.CRITICAL + 1):
        return ""  # the log level already says it
    return tag + " "


_FULLWIDTH = str.maketrans("，：；（）！？［］｛｝", ",:;()!?[]{}")


_HAN_KANA = re.compile(f"[{HAN_KANA}]")


def _fullwidth(m: "re.Match[str]", ctx: Context) -> str:
    # Chinese and Japanese write this punctuation full width, so a line with kana or CJK
    # ideographs keeps it; elsewhere (Korean, English) it becomes ASCII.
    s, i = m.string, m.start()
    end = s.find("\n", i)
    if _HAN_KANA.search(s, s.rfind("\n", 0, i) + 1, len(s) if end < 0 else end):
        return m.group(0)
    return m.group(0).translate(_FULLWIDTH)


def _quote_double(m: "re.Match[str]", ctx: Context) -> str:
    # Inside a double-quoted string (a JSON value, a logfmt message) a plain quote would end the
    # string, so it is escaped. "Inside" means an odd number of unescaped " earlier on the line.
    s, i = m.string, m.start()
    before = s[s.rfind("\n", 0, i) + 1:i]
    return '\\"' if sum(1 for j, c in enumerate(before) if c == '"' and (j == 0 or before[j - 1] != "\\")) % 2 else '"'


def _unwrap(m: "re.Match[str]", ctx: Context) -> str:
    return m.group(1)


def _opener(m: "re.Match[str]", ctx: Context) -> str:
    # Keep the line start (indent, dev's status tag, list marker) and drop the opener. The next
    # word, when it is a plain lowercase word with a vowel, starts the sentence now, so it gets a
    # capital letter ("npm", "k8s-node-01" and "api.example.com" stay as they are).
    word = m.group(2) or ""
    return m.group(1) + word[:1].upper() + word[1:]


def _literal(phrase: str) -> str:
    """A phrase as a pattern that every port's regex engine reads the same way."""
    return re.sub(r"([.^$*+?()\[\]{}|\\])", r"\\\1", phrase)


# Openers that carry no information and are safe to drop at the start of a line (step 3 of
# roadmap 0.7). Each needs its punctuation, or a following space when it has none, so
# "Great Lakes shard", "Boom gate" and "결론 필드" never match. The Korean `!` is already a `.`
# in reader by the time this runs; Japanese and Chinese accept full-width or ASCII punctuation.
OPENERS = {
    "en": ["Great news!", "Great news:", "Good news!", "Good news:", "Heads up:", "Heads up,", "Heads-up:",
           "Just so you know,", "Just a heads up:", "Quick update:", "Status update:", "Here's the summary:",
           "Here's a summary:", "Here is the summary:", "Here's a quick summary:", "Here's what happened:",
           "Here is what happened:", "Here you go:", "Here we go:", "Let's go!", "Let's see:", "Voila!",
           "Voilà!", "TL;DR:", "TL;DR,", "FYI:", "FYI,", "Hooray!", "Yay!", "Woohoo!", "Huzzah!", "Whew!",
           "Phew!", "Phew,", "Great job!", "Nice one!", "Awesome!", "Fantastic!", "Excellent!", "Wonderful!",
           "Brilliant!", "Good catch!", "Guess what?", "Ta-da!"],
    "ko": ["살펴보겠습니다.", "해볼게요.", "해보겠습니다.", "좋은 소식입니다!", "기쁜 소식입니다!", "좋은 소식이 있습니다!",
           "알려드립니다:", "알려 드립니다:", "짜잔!", "잘 됐네요!", "잘됐네요!", "멋지네요!", "요약하자면,", "정리하자면,",
           "다행스럽게도", "보시다시피", "확인해 보니", "확인해보니"],
    "ja": ["さて、", "お知らせです：", "良いニュースです！", "朗報です！", "まとめると、", "結論から言うと、", "ご覧の通り、",
           "というわけで、", "簡単に言うと、", "お待たせしました！"],
    "zh": ["好消息！", "总结一下：", "简单来说，", "如你所见，", "顺便说一下，", "综上所述，", "汇报一下：", "让我们看看。",
           "我来试试。"],
}
_ENDS = {"!": "[!.]+", "！": "[！!]", "：": "[：:]", "，": "[，,]"}


def _opener_pattern() -> str:
    alts = []
    for lang, phrases in OPENERS.items():
        for p in phrases:
            end = p[-1]
            if lang == "ko" and end == "!":
                alts.append(_literal(p[:-1]) + "[!.]+")  # tone.exclaim already made it "." in reader
            elif lang in ("ja", "zh") and end in _ENDS:
                alts.append(_literal(p[:-1]) + _ENDS[end])
            elif end.isalnum():
                alts.append(_literal(p) + "(?=[ \t])")
            else:
                alts.append(_literal(p))
    return (r"^([ \t]*(?:\[(?:OK|FAIL|WARN)\][ \t]+)?(?:[-*+][ \t]+|#{1,6}[ \t]+|\d+[.)][ \t]+)?)(?:"
            + "|".join(alts) + r")[ \t]*(?=\S)((?=[a-z]*[aeiouy])[a-z]+(?![\w.\-/:@]))?")


def _r(id: str, level: str, pattern: str, actions: Dict[str, Action], description: str,
       flags: int = 0, ascii: bool = False) -> Rule:
    return Rule(id, level, re.compile(pattern, flags), actions, description, ascii)


# Order matters: later rules assume earlier ones already ran.
RULES: tuple = (
    _r("space.invisible", "basic", "[​‌⁠﻿­]", _both(""), "zero-width or invisible character"),
    _r("space.nbsp", "basic", "[  　]", _both(" "), "non-breaking or ideographic space"),
    _r("width.fullwidth", "basic", "[，：；（）！？［］｛｝]", _both(_fullwidth), "full-width punctuation"),
    _r("quote.double", "basic", "[“”„]", _both(_quote_double), "curly double quote"),
    _r("quote.single", "basic", "[‘’‚]", _both("'"), "curly single quote"),
    _r("punct.ellipsis", "basic", "[…⋯]", _both("..."), "ellipsis character"),
    _r("punct.arrow", "basic", "[↔⇔]️?", _both("<->"), "arrow symbol"),
    _r("punct.arrow", "basic", "[→⇒➜➡➔⟶]️?", _both("->"), "arrow symbol"),
    _r("punct.arrow", "basic", "[←⇐⬅⟵]️?", _both("<-"), "arrow symbol"),
    _r("punct.bullet", "basic", "^([ \t]*)[•◦▪●▶►][ \t]*", _both(r"\1- "), "bullet symbol", re.M),
    _r("emoji.status", "basic", "\\A[ \t]*([" + "".join(_STATUS_OF) + "])️?[ \t]*", {"dev": _status_tag}, "status emoji"),
    # An emoji takes its trailing spaces with it, so "⚠️ text" on any line leaves no stray indent.
    # Bare combining marks (keycap "1️⃣ ") keep the space, or "1 단계" would become "1단계".
    _r("emoji.pictograph", "basic",
       "[" + _EMOJI_BASE + "][" + _EMOJI_CLASS + "]*[ \t]*|[" + _EMOJI_JOINERS + "]+",
       _both(""), "emoji or pictograph"),
    # Before the markdown rules: "‐‐‐" must become "---" while md.hr can still see it.
    _r("dash.hyphen", "basic", f"[{HYPHENS}]", _both("-"), "Unicode hyphen or minus"),
    _r("dash.wave", "basic", "[〜～]", _both("~"), "wave dash or full-width tilde"),
    _r("md.heading", "basic", r"^[ \t]*#{1,6}[ \t]+", _both(""), "markdown heading marker", re.M, ascii=True),
    _r("md.fence", "basic", r"^[ \t]*```[^\n]*", _both(""), "markdown code fence", re.M, ascii=True),
    _r("md.hr", "basic", r"^[ \t]*([-*_])[ \t]*(?:\1[ \t]*){2,}$", _both(""), "markdown horizontal rule", re.M, ascii=True),
    # Only **bold**: __x__ is far more often a Python name (__name__, __init__) than emphasis.
    _r("md.emphasis", "basic", r"\*\*(.+?)\*\*", _both(_unwrap), "markdown bold", ascii=True),
    _r("dash.run", "basic",
       f"([ \t]*)(?<![{TABLE_EDGES}{DASHES}{EU}{LINES}])([{DASHES}{EU}{LINES}]+)(?![{TABLE_EDGES}{DASHES}{EU}{LINES}])([ \t]*)",
       _both(_dash_run), "dash, 'ㅡ' or line character"),
    _r("dash.cjk-run", "basic", "[一ーｰ]{3,}", _both(""), "CJK look-alike separator"),
    _r("dash.ascii-run", "basic", r"(?<![=\-*#~_+|])([=\-*#~_+])\1{4,}(?![=\-*#~_+|])", _both(""), "ASCII separator", ascii=True),
    _r("tone.exclaim", "basic", "(?<=[가-힣])!+", {"reader": "."}, "exclamation after Korean text"),
    _r("tone.filler", "strong", r"(?:성공적으로|완벽하게|무사히|드디어)[ \t]*", {"reader": "", "dev": None}, "filler phrase"),
    # At strong, a known opener at the start of a line is dropped; the report-only rule after it
    # still flags chatty phrases anywhere, at every level.
    _r("tone.chatty", "strong", _opener_pattern(), _both(_opener), "chatty opener", re.M, ascii=True),
    _r("tone.chatty", "basic", r"\b(?:Let's|Here's|Voila|Awesome)\b|해볼게요|해보겠습니다|살펴보겠습니다", _both(None), "chatty phrase", ascii=True),
    _r("symbol.non-ascii", "strict", "[^\\w\\s\x00-\x7f\U000F0000-\U000FFFFD]", _both(None), "non-ASCII symbol"),
)

# Tidying after a rule changed a line: runs of spaces become one, and no space is left before a
# closing quote ('"Saved 3 rows 🎉"' -> '"Saved 3 rows"'). Lines no rule changed keep their
# spacing, so aligned columns and tables stay intact.
_MULTI_SPACE = re.compile(r"(?<=\S)[ \t]{2,}")
_QUOTE_SPACE = re.compile(r"[ \t]+(?=[\"'](?:[\s,;}\]]|$))")
_MAX_PASSES = 8


class Sanitizer:
    def __init__(self, profile: str = "reader", level: str = "basic", disable: Iterable[str] = (),
                 dash_inline: str = "colon", extra: Iterable[Rule] = ()):
        if profile not in PROFILES:
            raise ValueError(f"unknown profile {profile!r}, expected one of {PROFILES}")
        if level not in LEVELS:
            raise ValueError(f"unknown level {level!r}, expected one of {LEVELS}")
        if dash_inline not in DASH_INLINE:
            raise ValueError(f"unknown dash_inline {dash_inline!r}, expected one of {tuple(DASH_INLINE)}")
        off = tuple(disable)
        self.profile = profile
        self.dash_inline = DASH_INLINE[dash_inline]
        self.rules = tuple(
            r for r in (*RULES, *extra)
            if r.active(profile, level) and not any(r.id == d or r.id.startswith(d + ".") for d in off)
        )
        self._ascii_rules = tuple(r for r in self.rules if r.ascii)

    def _context(self, levelno: Optional[int]) -> Context:
        return Context(self.profile, self.dash_inline, levelno)

    def _apply(self, text: str, ctx: Context) -> str:
        for rule in self._ascii_rules if text.isascii() else self.rules:
            action = rule.actions[self.profile]
            if action is None:
                continue
            if callable(action):
                text = rule.pattern.sub(lambda m, a=action: a(m, ctx), text)
            else:
                text = rule.pattern.sub(action, text)
        return text

    def clean(self, text: str, levelno: Optional[int] = None) -> str:
        ctx = self._context(levelno)
        # Every line break the line splitter knows (\r, \u2028, ...) becomes \n, so ^ and $ in the rules see it too.
        text = "\n".join(text.splitlines())
        # Removing one trace can expose another (a dash before a bullet, "‒# x"); repeat until stable.
        for _ in range(_MAX_PASSES):
            cleaned = self._clean_once(text, ctx)
            if cleaned == text:
                break
            text = cleaned
        return text

    def _clean_once(self, text: str, ctx: Context) -> str:
        saved: list = []

        def protect(m: "re.Match[str]") -> str:
            kept = m.group(0)
            # reader drops the backticks, but only when the code itself is clean;
            # otherwise its content would be exposed to the rules on the next pass.
            if m.lastgroup == "code" and self.profile == "reader" and self._apply(m.group("code"), ctx) == m.group("code"):
                kept = m.group("code")
            saved.append(kept)
            return chr(_PUA + len(saved) - 1)

        masked = _PROTECT.sub(protect, text)
        applied = self._apply(masked, ctx)
        # No rule adds or removes a line break, so lines can be compared one to one. Tidy while
        # protected spans are still masked, so their spaces stay.
        text = "\n".join(
            _QUOTE_SPACE.sub("", _MULTI_SPACE.sub(" ", after)) if after != before else after
            for before, after in zip(masked.split("\n"), applied.split("\n"))
        )
        text = _PUA_RE.sub(lambda m: saved[ord(m.group(0)) - _PUA], text)

        lines = []
        for line in text.splitlines():
            line = line.rstrip() if lines else line.strip()  # the first kept line, not line 0
            if line:
                lines.append(line)
        return "\n".join(lines)

    def findings(self, text: str) -> list:
        """What clean() would change, with spans in the original text.

        Rules run in the same order and on the same intermediate text as clean(), so a
        fix reflects earlier rules (e.g. a dash next to ``**bold**`` is judged after the
        markdown is gone). Each character of the working text remembers the span of the
        original text it came from.
        """
        ctx = self._context(None)
        cur, spans = [], []  # working text and, per character, its (start, end) in `text`
        last = 0
        for m in _PROTECT.finditer(text):
            for i in range(last, m.start()):
                cur.append(text[i])
                spans.append((i, i + 1))
            cur.append(chr(_PUA))  # protected spans are opaque to every rule
            spans.append(m.span())
            last = m.end()
        for i in range(last, len(text)):
            cur.append(text[i])
            spans.append((i, i + 1))
        work = "".join(cur)

        found = []
        for rule in self._ascii_rules if work.isascii() else self.rules:
            action = rule.actions[self.profile]
            pieces, new_spans, pos = [], [], 0
            for m in rule.pattern.finditer(work):
                if action is None:
                    fix = None
                elif callable(action):
                    fix = action(m, ctx)
                else:
                    fix = m.expand(action)
                if m.end() > m.start():
                    start, end = spans[m.start()][0], spans[m.end() - 1][1]
                    if m.group(0).strip() and fix != m.group(0):
                        found.append(Finding(rule.id, rule.description, start, end, text[start:end].strip(), fix))
                if fix is None or fix == m.group(0):
                    continue
                pieces.append(work[pos:m.start()])
                new_spans.extend(spans[pos:m.start()])
                pieces.append(fix)
                new_spans.extend([(start, end)] * len(fix))
                pos = m.end()
            if pieces:
                pieces.append(work[pos:])
                new_spans.extend(spans[pos:])
                work, spans = "".join(pieces), new_spans
        found.sort(key=lambda f: (f.start, -f.end))
        kept: list = []
        for f in found:  # drop hits nested inside an earlier one (e.g. emoji.status + emoji.pictograph)
            if not any(k.start <= f.start and f.end <= k.end for k in kept):
                kept.append(f)
        return kept
