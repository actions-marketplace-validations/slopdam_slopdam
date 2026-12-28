<p align="center">
  <img src="https://raw.githubusercontent.com/slopdam/slopdam/main/docs/assets/logo.png" alt="slopdam logo: tangled lines held back by a dam, straight lines flowing out" width="140">
</p>

<h1 align="center">slopdam</h1>

<p align="center"><i>A dam for AI slop: em dashes, emoji, separator lines and markdown stay out of your logs.</i></p>

<p align="center"><b>English</b> | <a href="https://github.com/slopdam/slopdam/blob/main/README.ko.md">한국어</a></p>

<p align="center">
  <a href="https://github.com/slopdam/slopdam/actions/workflows/ci.yml"><img src="https://github.com/slopdam/slopdam/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <a href="https://pypi.org/project/slopdam/"><img src="https://img.shields.io/pypi/v/slopdam.svg" alt="PyPI"></a>
  <a href="https://pypi.org/project/slopdam/"><img src="https://img.shields.io/pypi/pyversions/slopdam.svg" alt="Python versions"></a>
  <a href="https://github.com/slopdam/slopdam/blob/main/spec/README.md"><img src="https://img.shields.io/badge/spec-conformance%20tested-informational.svg" alt="Spec: conformance tested"></a>
  <a href="https://github.com/slopdam/slopdam/blob/main/LICENSE"><img src="https://img.shields.io/badge/license-Apache--2.0-blue.svg" alt="License: Apache-2.0"></a>
  <a href="https://doi.org/10.5281/zenodo.25688761"><img src="https://img.shields.io/badge/DOI-10.5281%2Fzenodo.25688761-blue.svg" alt="DOI: 10.5281/zenodo.25688761"></a>
</p>

slopdam removes the traces AI coding tools leave in log messages and console output: em dashes and look-alike lines (including the Korean `ㅡ`), decorative emoji, separator lines, markdown bold, curly quotes and invisible characters. It cleans messages as they are written, and finds and fixes them in source code before they are committed.

The same trace becomes different text depending on who reads it:

```
input : ✅ **Saved** — 3 rows processed 🎉
reader: Saved: 3 rows processed
dev   : [OK] Saved - 3 rows processed
```

- `reader` (default): plain text for people, such as CLI messages, alerts and reports.
- `dev`: grep-friendly text for log files and collectors. Status emoji become `[OK]`, `[FAIL]` and `[WARN]` instead of disappearing.

![slopdam demo: a Python app logging reader text to the console and dev text to a file, slopdam check finding traces in Python and JavaScript log calls, slopdam fix previewing a diff, slopdam clean in a pipe, and a log of JSON lines, logfmt and a table cleaned with its structure intact](https://raw.githubusercontent.com/slopdam/slopdam/main/docs/assets/demo.gif)

<sub>Recorded from real runs on a sample project with <code>scripts/demo/make_demo.py</code>; every line of output is what slopdam printed.</sub>

## Highlights

- One engine, two profiles. Detection is shared; `reader` writes plain sentences for people and `dev` keeps information for tools. A logger can send `reader` text to the console and `dev` text to a file at the same time.
- Cleans logs as they are written. A `logging` formatter and filter, a structlog processor and a loguru patcher. Each handler gets its own result, tracebacks are never touched, and records that were only a separator line are dropped.
- Keeps structure. In JSON lines and logfmt only the message is cleaned and the line stays valid (a curly quote inside a string becomes `\"`). Tables, aligned columns, stack traces and diffs come out as they went in.
- Finds traces before they are committed. `slopdam check` reads Python through the syntax tree and JavaScript, TypeScript, Java, Kotlin, Go, Rust, Ruby, PHP and Swift line by line, looking only at log and print calls.
- Fixes Python safely. `slopdam fix` rewrites only the text inside string literals. Quotes, prefixes, escapes, f-string expressions and `%s` placeholders stay, and nothing is written unless the file still compiles.
- Korean-aware. The Hangul `ㅡ` in all three of its code points, `!` after Hangul, number ranges written with `~` as in Korean in `reader`, and Hangul, Hanja and kana text left alone.
- Conservative by design. URLs, inline code, `key=value` values (except the message of a logfmt line) and file paths are protected; dates, command line flags and `__name__` are not mistaken for traces. Rules are deterministic, and property-based tests check that cleaning twice changes nothing.
- Fits into CI. pre-commit hook, GitHub Action with pull request annotations, SARIF for code scanning, JSON output and stdin for editors. Every finding has a rule ID you can disable or ignore per line.
- Ready for other languages. The behavior is written down as a language-neutral [spec](https://github.com/slopdam/slopdam/blob/main/spec/README.md) with conformance cases. The JavaScript and TypeScript package [@slopdam/core](https://github.com/slopdam/slopdam/blob/main/js/README.md), the [Go module](https://github.com/slopdam/slopdam/blob/main/go/README.md), the [Java library](https://github.com/slopdam/slopdam/blob/main/java/README.md) and the [Rust crate](https://github.com/slopdam/slopdam/blob/main/rust/README.md) already pass all of them.
- No runtime dependencies. Python 3.9 to 3.13, typed.

## Screenshots

| Clean log output (reader on the console, dev in the file) | Find traces in Python and JavaScript |
|---|---|
| ![python app.py prints reader text, and app.log holds the dev text with an [OK] tag; the separator line is dropped](https://raw.githubusercontent.com/slopdam/slopdam/main/docs/assets/logging-en.png) | ![slopdam check lists each trace with file, line, column, rule ID and the suggested fix](https://raw.githubusercontent.com/slopdam/slopdam/main/docs/assets/check-en.png) |
| **Preview fixes to Python string literals** | **Clean any program's output in a pipe** |
| ![slopdam fix --diff shows the log calls rewritten, with the %d placeholders kept](https://raw.githubusercontent.com/slopdam/slopdam/main/docs/assets/fix-en.png) | ![echo piped into slopdam clean, then into slopdam --profile dev clean](https://raw.githubusercontent.com/slopdam/slopdam/main/docs/assets/pipe-en.png) |
| **Keep JSON lines, logfmt and tables intact** | **Try it in the browser** |
| ![a log with a JSON line, a logfmt line and a kubectl table; slopdam clean changes only the messages, escapes the quotes inside the JSON string and keeps the table's columns](https://raw.githubusercontent.com/slopdam/slopdam/main/docs/assets/structured-en.png) | [huggingface.co/spaces/slopdam/slopdam](https://huggingface.co/spaces/slopdam/slopdam): paste a log message and see the `reader` and `dev` output and every trace, with nothing sent to a server |

## Install

slopdam needs Python 3.9 or later and has no runtime dependencies. The optional chatter model is a separate extra (see [Chatty openers](#chatty-openers)).

```bash
pip install slopdam
```

## Clean log output

```python
import logging
from slopdam import PlainFilter, PlainFormatter

console = logging.StreamHandler()                    # read by people
console.setFormatter(PlainFormatter("%(message)s"))  # reader profile
console.addFilter(PlainFilter())                     # drop lines that were only separators

file = logging.FileHandler("app.log")                # read by tools
file.setFormatter(PlainFormatter("%(asctime)s %(levelname)s %(message)s", profile="dev"))
file.addFilter(PlainFilter(profile="dev"))

logging.basicConfig(level=logging.INFO, handlers=[console, file])
logging.info("✅ Synced %s rows — done", 3)
# console: Synced 3 rows: done
# app.log: 2026-11-23 ... INFO [OK] Synced 3 rows - done
```

- The original log record is never modified, so each handler can use its own profile.
- Tracebacks, URLs, inline code, `key=value` values and file paths are left untouched.

structlog and loguru work the same way. Neither library is required by slopdam.

```python
from slopdam.integrations.structlog import SlopdamProcessor
structlog.configure(processors=[structlog.processors.add_log_level,
                                SlopdamProcessor(profile="dev"),
                                structlog.processors.JSONRenderer()])

from slopdam.integrations.loguru import SlopdamPatcher
logger = logger.patch(SlopdamPatcher(profile="dev"))
```

The structlog processor cleans the event message only; pass `keys=["note"]` to clean other fields too.

## Lint and fix source code

```bash
slopdam check src/                # report traces in log and print calls; exit 1 if any
slopdam --profile dev check src/  # suggestions in the dev style
slopdam fix --diff src/           # preview fixes to Python string literals
slopdam fix src/                  # apply them
slopdam fix --verify src/         # apply them, proving nothing else changed
git diff | slopdam check -        # check text from stdin
cat app.py | slopdam check --stdin-filename app.py -   # stdin, checked like that file
```

```
src/sync.py:8:18: emoji.pictograph '✅' -> ''
src/sync.py:8:25: dash.run 'ㅡ' -> ': '
```

Python files are read through the syntax tree, so slopdam knows exactly where each string starts and ends. `slopdam fix` changes only the literal text: quotes, prefixes, escape sequences, f-string expressions and placeholders such as `%s` stay as they are, and nothing is written unless the result compiles. Strings inside the message count too: both sides of `+`, `%` and `.format()`, both branches of `a if c else b`, and the arguments of a translation helper such as `tr(...)` or `_(...)`. Other languages are checked line by line, template literals (`` `...${x}...` ``) included.

With `--verify`, each fixed file is checked before it is written: the syntax tree with string values blanked, and every token outside string literals (names, operators, comments, indentation and the whitespace between them) must be the same as before. A file that fails is left alone and reported with the reason, and the command exits with `3`. Use it when `fix` runs unattended, in CI or from an agent.

In a directory, `check` and `fix` skip what git ignores, build and cache folders (`node_modules`, `dist`, `.next`, `coverage`, ...) and minified files.

To skip a line, add `# slopdam: ignore`, or `# slopdam: ignore[emoji]` to skip one rule group.

## Report

`slopdam report` counts the traces in a codebase per 1,000 lines, by rule and by folder, so you can see where they are and whether the number goes down. It uses the same files, scopes and settings as `check`, and always exits `0`.

```bash
slopdam report src/                      # text
slopdam report --format json src/        # for scripts and dashboards
slopdam report --format markdown src/ >> "$GITHUB_STEP_SUMMARY"
slopdam report --depth 1 src/            # group by fewer folder levels (default 2, 0: full path)
```

```
slopdam report: 42 file(s), 6,310 lines, 18 finding(s), 2.85 per 1,000 lines
profile=reader level=basic scope=log-calls

By rule
  rule              findings  per 1,000
  emoji.pictograph        11       1.74
  dash.run                 7       1.11
```

It counts findings; it does not give a score or a grade. Whether code or text is correct or good is for tests, review and other linters.

## Configuration

slopdam reads `slopdam.toml`, or the `[tool.slopdam]` table in `pyproject.toml`. Command line options take precedence.

```toml
profile = "dev"
level = "basic"
disable = ["emoji.status"]

[lint]
scope = "log-calls"   # log-calls | strings | all
exclude = ["tests/**"]
```

## pre-commit and CI

```yaml
repos:
  - repo: https://github.com/slopdam/slopdam
    rev: v1.3.0
    hooks:
      - id: slopdam
```

GitHub Actions, with findings shown as annotations on the pull request ([slopdam on the GitHub Marketplace](https://github.com/marketplace/actions/slopdam)):

```yaml
- uses: actions/checkout@v7
- uses: slopdam/slopdam@v1.3.0
  with:
    paths: src/
    summary: "true"   # optional: add slopdam report to the job summary
```

`slopdam check --format` also writes `json`, `github` (workflow annotations) and `sarif` (GitHub code scanning and other SARIF viewers).

Exit codes: `0` clean, `1` traces found (or `fix --diff` has changes), `2` usage or configuration error, `3` `fix --verify` left a file alone.

## Claude Code

A plugin checks the log messages in every file Claude writes or edits and tells Claude what to fix, using your project's slopdam settings. It also adds a skill on writing plain log messages. It needs slopdam installed (`pip install slopdam`).

```
/plugin marketplace add slopdam/slopdam
/plugin install slopdam@slopdam
```

Details are in [claude-plugin/README.md](claude-plugin/README.md).

## MCP server

`slopdam mcp` serves two tools to agents and editors over the Model Context Protocol (stdio): `clean` returns cleaned text, and `check` lists the traces in text or in source files with rule ID, position and fix, without changing anything. It uses your project's slopdam settings, and a tool call can set `profile`, `level`, `dash_inline` and `disable`. It needs only slopdam itself.

```bash
claude mcp add slopdam -- slopdam mcp
```

Other clients take the same command in their MCP settings:

```json
{"mcpServers": {"slopdam": {"command": "slopdam", "args": ["mcp"]}}}
```

Options given before `mcp` become the defaults, for example `slopdam --profile dev mcp`.

## VS Code

An extension in [vscode/](vscode/README.md) shows each trace in the strings of log calls as a warning, with a quick fix for one finding or the whole file. It runs `@slopdam/core` in the editor, so no Python is needed. Install it from the [Visual Studio Marketplace](https://marketplace.visualstudio.com/items?itemName=slopdam.slopdam), or search for slopdam in the Extensions view.

## Pipe

```bash
tail -f app.log | slopdam clean
```

## Streaming model output

Clean model output while it streams, before it reaches the user. Each finished line comes out as soon as its line break arrives, and the pieces joined give exactly what `clean()` gives for the whole text.

```python
from slopdam.stream import clean_stream, aclean_stream

for piece in clean_stream(chunk.text for chunk in response):   # any iterable of str
    print(piece, end="", flush=True)

async for piece in aclean_stream(deltas, profile="dev"):         # any async iterable of str
    ...
```

Each piece after the first starts with the line break before it, so a line is shown when it is finished. `StreamCleaner` is the engine under both: `feed(chunk)` returns the text that is ready, `close()` the rest. JavaScript has the same in `@slopdam/core/stream`.

## Chatty openers

At the `strong` level the rules remove about 80 known openers (`Great news!`, `Heads up:`, `살펴보겠습니다.`, `さて、`). For the ones no list can hold, there is an optional model, [slopdam/chatter-tagger](https://huggingface.co/slopdam/chatter-tagger), for English, Korean, Japanese, Chinese and Spanish. It runs after the rules, only deletes an opener at the start of a line (on a JSON line, a logfmt line or a line with a timestamp and level in front, at the start of the message), and every deletion passes a fixed guard, so a line it is unsure about comes back unchanged. It is off unless you ask for it, and it is a separate install (transformers and torch, about 540 MB for the model on first use).

```bash
pip install "slopdam[chatter]"
tail -f app.log | slopdam clean --chatter
```

```python
from slopdam.chatter import strip
strip(["Woohoo, the cache is warm again", "Finally block ran in auth"])
# ['The cache is warm again', 'Finally block ran in auth']
```

The model card has its evaluation and limits. You can also try it in the browser: turn on the model in the [demo](https://huggingface.co/spaces/slopdam/slopdam) (an int8 export, 129 MB, downloaded once).

## Performance

Per line, on the 5,000 test lines of [log-slop](https://huggingface.co/datasets/slopdam/log-slop), `reader` profile at the `basic` level, on an Apple M5:

| | Median | p99 | Lines per second |
|---|---:|---:|---:|
| Python 3.11 | 16 µs | 67 µs | 53,000 |
| JavaScript (Node 24) | 5 µs | 22 µs | 169,000 |
| Go 1.27 | 24 µs | 122 µs | 32,000 |
| Rust 1.100 | 26 µs | 132 µs | 30,000 |
| Chatter model (optional), CPU | 6.2 ms | 15.8 ms | 144 |

`dev` costs the same and `strong` about 10% more. To measure on your machine: `python scripts/bench_lines.py`, with `--chatter` for the model.

## Other languages

slopdam is built to work the same way in every language.

- **Now:** `slopdam check` lints log and print calls in JavaScript, TypeScript, Java, Kotlin, Go, Rust, Ruby, PHP and Swift line by line, and the pre-commit hook and GitHub Action cover the same files. `slopdam clean` cleans the output of any program through a pipe: `node server.js 2>&1 | slopdam --profile dev clean`.
- **Native packages:** the behavior is defined independently of Python in [spec/](https://github.com/slopdam/slopdam/blob/main/spec/README.md): the rule catalog and conformance cases that every port must pass. The JavaScript and TypeScript package [@slopdam/core](https://github.com/slopdam/slopdam/blob/main/js/README.md) lives in `js/` and the Go module [github.com/slopdam/slopdam/go](https://github.com/slopdam/slopdam/blob/main/go/README.md) in `go/`; the Java library [io.github.slopdam:slopdam](https://github.com/slopdam/slopdam/blob/main/java/README.md) in `java/`, and the Rust crate [slopdam](https://github.com/slopdam/slopdam/blob/main/rust/README.md), with a `tracing` formatter, in `rust/`; all of them pass every case.

## Rules

Every rule has an ID such as `dash.run` or `emoji.pictograph`, and can be turned off by ID or by group (`--disable emoji`). Profiles decide what a trace becomes, and levels decide how far slopdam goes: `basic` (default), `strong` (also removes filler words) and `strict` (also reports any non-ASCII symbol). See [docs/RULES.md](https://github.com/slopdam/slopdam/blob/main/docs/RULES.md) for the full catalog, and the [rule reference](https://slopdam.github.io/slopdam/rules/) on the documentation site for each rule's pattern and examples.

## Contributing

Contributions are welcome. Please read [CONTRIBUTING.md](https://github.com/slopdam/slopdam/blob/main/CONTRIBUTING.md); every commit needs a DCO sign-off (`git commit -s`). Report security issues privately as described in [SECURITY.md](https://github.com/slopdam/slopdam/blob/main/SECURITY.md). Project decisions follow [GOVERNANCE.md](https://github.com/slopdam/slopdam/blob/main/GOVERNANCE.md), and the community follows the [Code of Conduct](https://github.com/slopdam/slopdam/blob/main/CODE_OF_CONDUCT.md).

## Citation

If you use slopdam in research or a publication, please cite it. The metadata is in [CITATION.cff](https://github.com/slopdam/slopdam/blob/main/CITATION.cff), and GitHub's "Cite this repository" button turns it into BibTeX or APA. The DOI [10.5281/zenodo.25688761](https://doi.org/10.5281/zenodo.25688761) stands for all versions and leads to the latest one; to cite the exact version you used, take its own DOI from that page. Citing is a request, not a license condition.

```bibtex
@software{slopdam,
  title  = {slopdam: deterministic removal of AI-generated traces from log messages},
  author = {{The slopdam Authors}},
  year   = {2026},
  doi    = {10.5281/zenodo.25688761},
  url    = {https://github.com/slopdam/slopdam}
}
```

## License

[Apache-2.0](https://github.com/slopdam/slopdam/blob/main/LICENSE). If you redistribute slopdam or something built from it, keep the license and the attribution in [NOTICE](https://github.com/slopdam/slopdam/blob/main/NOTICE). Versions released under MIT stay under MIT. Third-party components are listed in [THIRD_PARTY_NOTICES.md](https://github.com/slopdam/slopdam/blob/main/THIRD_PARTY_NOTICES.md).
