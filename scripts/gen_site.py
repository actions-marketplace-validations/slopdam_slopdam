# SPDX-License-Identifier: Apache-2.0
"""Build the documentation site (GitHub Pages) from spec/ and docs/RULES*.md.

    python scripts/gen_site.py [OUT]     write the site to OUT (default: site/)
    python scripts/gen_site.py --check   only check that docs/RULES*.md lists every rule in spec/

The rule reference is generated: one entry per rule in spec/rules.json, in the order the
rules run, with its level, what it matches and what each profile makes of it (from the table
in docs/RULES.md or docs/RULES.ko.md), its pattern, and examples taken from the conformance
cases where the Python reference reports it. Standard library only.
"""
from __future__ import annotations

import html
import json
import re
import shutil
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

import slopdam  # noqa: E402
from slopdam import Sanitizer  # noqa: E402

SPEC = json.loads((ROOT / "spec" / "rules.json").read_text(encoding="utf-8"))
CONFORMANCE = json.loads((ROOT / "spec" / "conformance.json").read_text(encoding="utf-8"))
REPO = "https://github.com/slopdam/slopdam"
LEVELS = SPEC["levels"]
MAX_EXAMPLES = 3

TEXT = {
    "en": {
        "lang": "en",
        "other": ("ko", "한국어"),
        "home": "Home",
        "rules": "Rules",
        "title": "slopdam",
        "tagline": "A dam for AI slop: em dashes, emoji, separator lines and markdown stay out of your logs.",
        "intro": "slopdam removes the traces AI coding tools leave in log messages and console output: "
                 "em dashes and look-alike lines (including the Korean <code>ㅡ</code>), decorative emoji, "
                 "separator lines, markdown bold, curly quotes and invisible characters. It cleans messages "
                 "as they are written, and finds and fixes them in source code before they are committed.",
        "profiles": "<code>reader</code> (default) is plain text for people; <code>dev</code> is grep-friendly "
                    "text for log files, where status emoji become <code>[OK]</code>, <code>[FAIL]</code> and "
                    "<code>[WARN]</code>.",
        "install": "Install",
        "packages": "Every package passes the same conformance cases in <a href=\"{repo}/blob/main/spec/README.md\">spec/</a>.",
        "rows": [
            ("Python", "pip install slopdam", "https://pypi.org/project/slopdam/"),
            ("JavaScript, TypeScript", "npm install @slopdam/core", "https://www.npmjs.com/package/@slopdam/core"),
            ("Go", "go get github.com/slopdam/slopdam/go", "https://pkg.go.dev/github.com/slopdam/slopdam/go"),
            ("Rust", "cargo add slopdam", "https://crates.io/crates/slopdam"),
            ("Java", "io.github.slopdam:slopdam", "{repo}/blob/main/java/README.md"),
        ],
        "more": "More",
        "links": [
            ("Rule reference", "rules/"),
            ("README", "{repo}/blob/main/README.md"),
            ("Try it in the browser", "https://huggingface.co/spaces/slopdam/slopdam"),
            ("VS Code extension", "https://marketplace.visualstudio.com/items?itemName=slopdam.slopdam"),
            ("Changelog", "{repo}/blob/main/CHANGELOG.md"),
        ],
        "ref_title": "Rule reference",
        "ref_note": "Generated from <a href=\"{repo}/blob/main/spec/rules.json\">spec/rules.json</a> (spec version {spec}) "
                    "for slopdam {version}. Examples are conformance cases, so every package produces exactly these outputs.",
        "level": "Level",
        "matches": "Matches",
        "pattern": "Pattern",
        "examples": "Examples",
        "input": "input",
        "options": "options",
        "contents": "Rules in order",
        "footer": "Apache License 2.0. Generated from the repository by scripts/gen_site.py.",
    },
    "ko": {
        "lang": "ko",
        "other": ("en", "English"),
        "home": "홈",
        "rules": "규칙",
        "title": "slopdam",
        "tagline": "AI가 남기는 흔적을 막는 댐: 엠대시, 이모지, 구분선, 마크다운이 로그에 들어가지 않게 합니다.",
        "intro": "slopdam은 AI 코딩 도구가 로그 메시지와 콘솔 출력에 남기는 흔적을 지웁니다. 엠대시와 비슷하게 생긴 선"
                 "(한글 <code>ㅡ</code> 포함), 장식용 이모지, 구분선, 마크다운 굵게, 둥근 따옴표, 보이지 않는 문자입니다. "
                 "메시지가 쓰일 때 정리하고, 커밋하기 전에 소스 코드에서 찾아 고칩니다.",
        "profiles": "<code>reader</code>(기본)는 사람이 읽는 평범한 문장이고, <code>dev</code>는 로그 파일에서 grep하기 좋은 "
                    "형태로, 상태 이모지가 <code>[OK]</code>, <code>[FAIL]</code>, <code>[WARN]</code>이 됩니다.",
        "install": "설치",
        "packages": "모든 패키지가 <a href=\"{repo}/blob/main/spec/README.ko.md\">spec/</a>의 같은 적합성 사례를 통과합니다.",
        "rows": [
            ("Python", "pip install slopdam", "https://pypi.org/project/slopdam/"),
            ("JavaScript, TypeScript", "npm install @slopdam/core", "https://www.npmjs.com/package/@slopdam/core"),
            ("Go", "go get github.com/slopdam/slopdam/go", "https://pkg.go.dev/github.com/slopdam/slopdam/go"),
            ("Rust", "cargo add slopdam", "https://crates.io/crates/slopdam"),
            ("Java", "io.github.slopdam:slopdam", "{repo}/blob/main/java/README.ko.md"),
        ],
        "more": "더 보기",
        "links": [
            ("규칙 레퍼런스", "rules/"),
            ("README", "{repo}/blob/main/README.ko.md"),
            ("브라우저에서 써 보기", "https://huggingface.co/spaces/slopdam/slopdam"),
            ("VS Code 확장", "https://marketplace.visualstudio.com/items?itemName=slopdam.slopdam"),
            ("변경 기록", "{repo}/blob/main/CHANGELOG.md"),
        ],
        "ref_title": "규칙 레퍼런스",
        "ref_note": "slopdam {version}의 <a href=\"{repo}/blob/main/spec/rules.json\">spec/rules.json</a>(명세 버전 {spec})에서 "
                    "생성했습니다. 예시는 적합성 사례라서 모든 패키지가 정확히 이 결과를 냅니다.",
        "level": "레벨",
        "matches": "탐지",
        "pattern": "패턴",
        "examples": "예시",
        "input": "입력",
        "options": "옵션",
        "contents": "실행 순서",
        "footer": "Apache License 2.0. 저장소에서 scripts/gen_site.py로 생성했습니다.",
    },
}


# --- a small Markdown renderer, enough for docs/RULES*.md ---------------------------------

def inline(text: str) -> str:
    out = []
    for i, part in enumerate(re.split(r"(`[^`]*`)", text)):
        if i % 2:
            out.append("<code>" + html.escape(part[1:-1].replace("\\|", "|")) + "</code>")
            continue
        s = html.escape(part.replace("\\|", "|"), quote=False)
        s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
        s = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", lambda m: f'<a href="{link(m.group(2))}">{m.group(1)}</a>', s)
        out.append(s)
    return "".join(out)


def link(href: str) -> str:
    if re.match(r"[a-z]+:", href) or href.startswith("#"):
        return href
    return f"{REPO}/blob/main/docs/{href}"


def cells(line: str) -> list:
    return [c.strip() for c in re.split(r"(?<!\\)\|", line.strip().strip("|"))]


def markdown(text: str) -> str:
    lines, out, i = text.split("\n"), [], 0
    while i < len(lines):
        line = lines[i]
        if not line.strip():
            i += 1
        elif m := re.match(r"(#{1,4}) (.*)", line):
            n = len(m.group(1)) + 1
            out.append(f'<h{n} id="{slug(m.group(2))}">{inline(m.group(2))}</h{n}>')
            i += 1
        elif line.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                rows.append(cells(lines[i]))
                i += 1
            head, body = rows[0], [r for r in rows[2:]]
            out.append("<table><thead><tr>" + "".join(f"<th>{inline(c)}</th>" for c in head) + "</tr></thead><tbody>"
                       + "".join("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>" for r in body)
                       + "</tbody></table>")
        elif re.match(r"(\d+\.|-) ", line):
            tag = "ol" if line[0].isdigit() else "ul"
            items = []
            while i < len(lines) and re.match(r"(\d+\.|-) ", lines[i]):
                items.append(re.sub(r"^(\d+\.|-) ", "", lines[i]))
                i += 1
            out.append(f"<{tag}>" + "".join(f"<li>{inline(x)}</li>" for x in items) + f"</{tag}>")
        else:
            para = []
            while i < len(lines) and lines[i].strip() and not re.match(r"(#|\||\d+\. |- )", lines[i]):
                para.append(lines[i])
                i += 1
            out.append(f"<p>{inline(' '.join(para))}</p>")
    return "\n".join(out)


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9.\-]+", "-", re.sub(r"`", "", text.lower())).strip("-")


# --- the rule reference --------------------------------------------------------------------

def rule_groups() -> list:
    """Spec rules by (id, level), in the order they run; punct.arrow has three patterns."""
    groups = {}
    for r in SPEC["rules"]:
        groups.setdefault((r["id"], r["level"]), []).append(r)
    return list(groups.items())


def rules_doc(lang: str) -> tuple:
    """The catalog table of docs/RULES(.ko).md as {(id, level): row}, and the rest of the page."""
    path = ROOT / "docs" / ("RULES.ko.md" if lang == "ko" else "RULES.md")
    lines = path.read_text(encoding="utf-8").split("\n")
    start = next(i for i, l in enumerate(lines) if l.startswith("| ID"))
    end = next(i for i in range(start, len(lines)) if not lines[i].startswith("|"))
    rows = {}
    for line in lines[start + 2:end]:
        c = cells(line)
        for rid in re.findall(r"`([a-z]+\.[a-z\-]+)`", c[0]):
            rows[(rid, c[1])] = {"matches": c[2], "reader": c[3], "dev": c[4], "headers": cells(lines[start])}
    intro = [l for l in lines[1:start] if l.strip() and not l.startswith("[English]")]
    return rows, "\n".join(intro), "\n".join(lines[end:])


def check() -> list:
    errors = []
    groups = {key for key, _ in rule_groups()}
    for lang in TEXT:
        rows, _, _ = rules_doc(lang)
        name = "docs/RULES.ko.md" if lang == "ko" else "docs/RULES.md"
        errors += [f"{name}: no row for {rid} at level {lvl}" for rid, lvl in sorted(groups - set(rows))]
        errors += [f"{name}: {rid} at level {lvl} is not in spec/rules.json" for rid, lvl in sorted(set(rows) - groups)]
    return errors


def examples() -> dict:
    """Conformance cases by the (rule id, level) the Python reference reports in them."""
    found = {}
    for group in CONFORMANCE["groups"]:
        for case in group["cases"]:
            opts = case.get("options", {})
            level = opts.get("level", "basic")
            ids = set()
            for profile in ("reader", "dev"):  # emoji.status only runs in dev
                s = Sanitizer(profile, level=level, dash_inline=opts.get("dash_inline", "colon"))
                ids |= {f.rule_id for f in s.findings(case["input"])}
            for rid in ids:
                # the group at the highest level that runs at this case's level
                levels = [lvl for (i, lvl), _ in rule_groups() if i == rid and LEVELS.index(lvl) <= LEVELS.index(level)]
                if levels:
                    key = (rid, max(levels, key=LEVELS.index))
                    found.setdefault(key, []).append(case)
    # findings() skips whitespace-only matches (space.nbsp): fall back to the rule's own pattern
    for key, patterns in rule_groups():
        if key not in found:
            found[key] = [c for g in CONFORMANCE["groups"] for c in g["cases"]
                          if any(re.search(p["pattern"], c["input"], re.M if "multiline" in p["flags"] else 0)
                                 for p in patterns)]
    for key, cases in found.items():
        cases.sort(key=lambda c: (len(c["input"]), c["input"]))
        seen, keep = set(), []
        for c in cases:
            if c["input"] not in seen:
                seen.add(c["input"])
                keep.append(c)
        found[key] = keep[:MAX_EXAMPLES]
    return found


def show(s: str) -> str:
    """A sample string, with tabs, line breaks and invisible or unusual spaces made visible."""
    out = []
    for ch in s:
        if ch == "\t":
            out.append("<span class=ws>⇥</span>")
        elif ch == "\n":
            out.append("<span class=ws>⏎</span>\n")
        elif ch != " " and unicodedata.category(ch) in ("Zs", "Cf", "Cc", "Zl", "Zp"):
            out.append(f'<span class=cp title="{unicodedata.name(ch, "")}">U+{ord(ch):04X}</span>')
        else:
            out.append(html.escape(ch))
    return "".join(out)


def rule_page(lang: str) -> str:
    t = TEXT[lang]
    rows, intro, rest = rules_doc(lang)
    ex = examples()
    index, cards = [], []
    for (rid, level), patterns in rule_groups():
        shared = sum(1 for (i, _), _ in rule_groups() if i == rid) > 1  # tone.chatty runs at two levels
        anchor = f"{rid}-{level}" if shared else rid
        row = rows[(rid, level)]
        index.append(f'<li><a href="#{anchor}"><code>{rid}</code></a> <span class="lvl lvl-{level}">{level}</span></li>')
        pats = "".join(f"<pre>{html.escape(p['pattern'])}</pre>" for p in patterns)
        samples = ""
        for c in ex.get((rid, level), []):
            opts = c.get("options", {})
            o = " ".join(f"{k}={v}" for k, v in opts.items())
            samples += ("<table class=ex><tbody>"
                        + (f"<tr><th>{t['options']}</th><td><code>{html.escape(o)}</code></td></tr>" if o else "")
                        + f"<tr><th>{t['input']}</th><td><pre>{show(c['input'])}</pre></td></tr>"
                        + f"<tr><th>reader</th><td><pre>{show(c['reader'])}</pre></td></tr>"
                        + f"<tr><th>dev</th><td><pre>{show(c['dev'])}</pre></td></tr></tbody></table>")
        heads = row["headers"]
        cards.append(f"""<section class=rule id="{anchor}">
<h3><code>{rid}</code> <span class="lvl lvl-{level}">{level}</span></h3>
{f"<p class=desc>{html.escape(patterns[0]['description'])}</p>" if lang == "en" else ""}
<table class=kv><tbody>
<tr><th>{t['matches']}</th><td>{inline(row['matches'])}</td></tr>
<tr><th>{inline(heads[3])}</th><td>{inline(row['reader'])}</td></tr>
<tr><th>{inline(heads[4])}</th><td>{inline(row['dev'])}</td></tr>
</tbody></table>
<details><summary>{t['pattern']}</summary>{pats}</details>
{f"<h4>{t['examples']}</h4>{samples}" if samples else ""}
</section>""")
    note = t["ref_note"].format(repo=REPO, spec=SPEC["spec_version"], version=slopdam.__version__)
    body = (f"<h1>{t['ref_title']}</h1><p class=note>{note}</p>{markdown(intro)}"
            f"<nav class=toc><h2>{t['contents']}</h2><ol>{''.join(index)}</ol></nav>"
            + "\n".join(cards) + markdown(rest))
    return page(lang, t["ref_title"], body, depth=1, here="rules")


def home_page(lang: str) -> str:
    t = TEXT[lang]
    rows = "".join(f'<tr><td><a href="{u.format(repo=REPO)}">{name}</a></td><td><code>{html.escape(cmd)}</code></td></tr>'
                   for name, cmd, u in t["rows"])
    links = "".join(f'<li><a href="{u.format(repo=REPO)}">{name}</a></li>' for name, u in t["links"])
    s = Sanitizer("reader"), Sanitizer("dev")
    sample = "✅ **Saved** — 3 rows processed 🎉"
    demo = (f"<pre class=demo><span class=k>input :</span> {html.escape(sample)}\n"
            f"<span class=k>reader:</span> {html.escape(s[0].clean(sample))}\n"
            f"<span class=k>dev   :</span> {html.escape(s[1].clean(sample))}</pre>")
    body = (f'<header class=hero><img src="{"../" if lang == "ko" else ""}assets/logo.svg" alt="" width="96" height="96">'
            f"<h1>{t['title']}</h1><p class=tagline>{t['tagline']}</p></header>"
            f"<p>{t['intro']}</p>{demo}<p>{t['profiles']}</p>"
            f"<h2>{t['install']}</h2><table><tbody>{rows}</tbody></table><p>{t['packages'].format(repo=REPO)}</p>"
            f"<h2>{t['more']}</h2><ul>{links}</ul>")
    return page(lang, "slopdam", body, depth=0, here="home")


def page(lang: str, title: str, body: str, depth: int, here: str) -> str:
    t = TEXT[lang]
    up = "../" * (depth + (lang == "ko"))  # to the site root
    base = up + ("ko/" if lang == "ko" else "")  # to this language's root
    other_lang, other_name = t["other"]
    other = up + ("ko/" if other_lang == "ko" else "") + ("rules/" if here == "rules" else "")
    nav = (f'<a href="{base}" class="{"on" if here == "home" else ""}">{t["home"]}</a>'
           f'<a href="{base}rules/" class="{"on" if here == "rules" else ""}">{t["rules"]}</a>'
           f'<a href="{REPO}">GitHub</a><a href="{other}" hreflang="{other_lang}">{other_name}</a>')
    return f"""<!DOCTYPE html>
<html lang="{t['lang']}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}{"" if title == "slopdam" else " | slopdam"}</title>
<meta name="description" content="{html.escape(t['tagline'])}">
<link rel="icon" href="{up}assets/logo.svg" type="image/svg+xml">
<link rel="stylesheet" href="{up}assets/style.css">
</head>
<body>
<nav class=top><a href="{base}" class=brand><img src="{up}assets/logo.svg" alt="" width="24" height="24"> slopdam</a><span>{nav}</span></nav>
<main>
{body}
</main>
<footer>{t['footer']}</footer>
</body>
</html>
"""


CSS = """:root{color-scheme:light dark;--fg:#1f2328;--muted:#59636e;--bg:#fff;--soft:#f6f8fa;--line:#d1d9e0;--accent:#0969da}
@media (prefers-color-scheme:dark){:root{--fg:#e6edf3;--muted:#9198a1;--bg:#0d1117;--soft:#151b23;--line:#3d444d;--accent:#4493f8}}
*{box-sizing:border-box}
body{margin:0;font:16px/1.6 -apple-system,BlinkMacSystemFont,"Segoe UI","Noto Sans KR","Apple SD Gothic Neo",sans-serif;color:var(--fg);background:var(--bg)}
a{color:var(--accent);text-decoration:none}a:hover{text-decoration:underline}
nav.top{display:flex;justify-content:space-between;align-items:center;gap:1rem;flex-wrap:wrap;padding:.6rem 1.25rem;border-bottom:1px solid var(--line)}
nav.top .brand{display:flex;align-items:center;gap:.5rem;font-weight:600;color:var(--fg)}
nav.top span a{margin-left:1rem;color:var(--muted)}nav.top span a.on{color:var(--fg);font-weight:600}
main{max-width:960px;margin:0 auto;padding:1.5rem 1.25rem 3rem}
footer{max-width:960px;margin:0 auto;padding:1rem 1.25rem 2rem;color:var(--muted);font-size:.85rem;border-top:1px solid var(--line)}
.hero{text-align:center;padding:1.5rem 0 .5rem}.hero h1{margin:.3rem 0 0;font-size:2.4rem}.tagline{color:var(--muted);font-style:italic}
code,pre{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,"D2Coding",monospace;font-size:.9em}
code{background:var(--soft);padding:.1em .35em;border-radius:4px}
pre{background:var(--soft);padding:.6rem .8rem;border-radius:6px;overflow-x:auto;margin:0;white-space:pre-wrap;word-break:break-all}
pre.demo{margin:1rem 0}.k{color:var(--muted)}.ws{color:var(--muted)}
.cp{font-size:.7em;color:var(--accent);border:1px solid var(--line);border-radius:3px;padding:0 .2em;margin:0 .1em;vertical-align:middle}
table{border-collapse:collapse;width:100%;margin:1rem 0;font-size:.95rem}
th,td{border:1px solid var(--line);padding:.4rem .6rem;text-align:left;vertical-align:top}
thead th{background:var(--soft)}
.toc ol{columns:2;padding-left:1.5rem}@media (max-width:640px){.toc ol{columns:1}}
.rule{border:1px solid var(--line);border-radius:8px;padding:.2rem 1rem 1rem;margin:1.25rem 0}
.rule h3{margin:.8rem 0 .2rem}.rule h4{margin:1rem 0 .3rem}.desc{color:var(--muted);margin:0 0 .5rem}
table.kv th{width:9rem;background:var(--soft)}
table.ex{margin:.5rem 0}table.ex th{width:6rem;background:var(--soft);font-weight:500}table.ex pre{padding:0;background:none}
details{margin-top:.5rem}summary{cursor:pointer;color:var(--muted)}details pre{margin-top:.4rem}
.lvl{font-size:.75rem;font-weight:500;padding:.1em .5em;border-radius:1em;border:1px solid var(--line);color:var(--muted);vertical-align:middle}
.lvl-strong{border-color:#bf8700;color:#bf8700}.lvl-strict{border-color:#cf222e;color:#cf222e}
.note{color:var(--muted)}
"""


def build(out: Path) -> None:
    if out.exists():
        shutil.rmtree(out)
    (out / "assets").mkdir(parents=True)
    shutil.copy(ROOT / "docs" / "assets" / "logo.svg", out / "assets" / "logo.svg")
    (out / "assets" / "style.css").write_text(CSS, encoding="utf-8")
    for lang in TEXT:
        base = out / ("ko" if lang == "ko" else "")
        (base / "rules").mkdir(parents=True, exist_ok=True)
        (base / "index.html").write_text(home_page(lang), encoding="utf-8")
        (base / "rules" / "index.html").write_text(rule_page(lang), encoding="utf-8")
    (out / ".nojekyll").write_text("", encoding="utf-8")


def main(argv: list) -> int:
    errors = check()
    for e in errors:
        print(e, file=sys.stderr)
    if errors or "--check" in argv:
        return 1 if errors else 0
    out = Path(next((a for a in argv if not a.startswith("-")), ROOT / "site"))
    build(out)
    print(f"wrote {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
