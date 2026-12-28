# Changelog

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/). Versioning follows the output stability policy in [GOVERNANCE.md](GOVERNANCE.md).

## [Unreleased]

### Added
- A DOI for all versions, [10.5281/zenodo.25688761](https://doi.org/10.5281/zenodo.25688761), in `CITATION.cff`, `NOTICE` and the README. Zenodo archives each GitHub release and gives it its own DOI; 1.3.0 is the first one.

### Fixed
- The README's pipe example put `--profile dev` after `clean`, which exits with code 2. Options for every command go before it: `slopdam --profile dev clean`.

## [1.3.0] - 2026-12-27

The first release under Apache-2.0. The code and its output are the same as in 1.2.0.

### Added
- `CITATION.cff`, for GitHub's "Cite this repository" button and for archives such as Zenodo.

### Changed
- The license is now Apache-2.0 instead of MIT. Redistributors have to pass on the attribution in the new `NOTICE` file, contributors grant a patent license, and the license grants no right to the project name. Versions already released stay under MIT. This covers every package in the repository; the log-slop dataset stays under MIT. No output changes.

## [1.2.0] - 2026-12-13

chatter-tagger v3: `--chatter` removes openers in Spanish and inside JSON, logfmt and timestamped lines. No output changes from 1.1.0; every released conformance case keeps its output.

### Added
- chatter-tagger v3 (#88): trained on log-slop v8, it removes openers in Spanish too, and inside JSON, logfmt and timestamped lines. On v8 `test` it removes 93.3% of unseen openers (91.2% counting the ones the guard keeps by design) and changes none of the lines it should leave alone; v2 removes 81.6% there and changes 5.4%, mostly held-out labels. It was gated by handwritten set 10, written before training, and removes fewer English and Korean openers than v2 on sets 3 and 4. The model card has the full evaluation. `slopdam.chatter` (`--chatter`) and the Space now load v3 at a pinned revision; log-slop v8 is on the Hub.
- log-slop v8: the generator adds English and Korean label lines, more Korean openers, and a new held-out `test` split (templates, openers, labels and look-alike lines) with a new seed; the held-out lists of v6 and v7 move to training.

### Changed
- The chatter guard never deletes a span that is one Latin word and an ASCII colon (`Source:`, `Nivel:`, `Update:`), in `slopdam.chatter` and the Space: such a word is a label far more often than an opener, as with the full-width colon rule. `Quick update:` can still be deleted. The rules' output does not change.

## [1.1.0] - 2026-12-12

slopdam for agents: an MCP server, a streaming filter, `fix --verify` and `report`. No output changes from 1.0.0; every released conformance case keeps its output.

### Added
- `slopdam mcp`: a Model Context Protocol server over stdio, standard library only (#84). Its `clean` tool returns cleaned text and its `check` tool returns findings (rule ID, line, column, fix) for text or for files and directories, read-only, with the same file walking and scopes as `slopdam check`. Settings come from the project's slopdam.toml or pyproject.toml, then options given before `mcp`, then the tool call. Results carry `structuredContent` for clients on protocol 2025-06-18 or later. No output changes.
- `python -m slopdam` runs the CLI.
- `slopdam.stream`: clean text while it streams, one finished line at a time (#85). `clean_stream` takes any iterable of strings, `aclean_stream` an async iterable such as the deltas of a streaming model response, and `StreamCleaner` has `feed()` and `close()`. The pieces joined equal `clean()` of the whole text; tests check every conformance input split at random points and as single characters. No output changes.
- `slopdam fix --verify` (#86): before writing a fixed file, check that nothing but the text inside string literals changed. The syntax trees are compared with string values blanked (f-string expressions and format specs are kept), and the tokens outside string literals, with the whitespace between them, must match. A file that fails is left alone and reported with the reason; the command exits with 3. `slopdam.fixer.verify_fix(before, after)` returns the reason or None. Every fix in the test suite is now checked this way, and fixes over the Python standard library pass on 3.9, 3.12 and 3.15. No output changes.
- `slopdam report` (#87): files, lines and findings per 1,000 lines, by rule and by folder (`--depth`), as text, JSON or Markdown for `$GITHUB_STEP_SUMMARY`. It uses the same files, scopes and settings as `check` and always exits 0. It counts findings; it gives no score, weights or grades. The GitHub Action gains `summary: "true"`, which adds the report to the job summary before the check runs; this repository's dogfood job uses it. No output changes.
- The chatter tagger (`--chatter`, `slopdam.chatter`) now reads the message of a JSON line (`msg`, `message`), a logfmt line (`msg`, `message`, `error`, `errmsg`) or a line with a timestamp and level in front, and puts the result back with the rest of the line unchanged (#88). Before, an opener there was never removed. The browser Space does the same. The guard also keeps Spanish log levels (`Advertencia:`, `Información:`). The rules' output does not change.
- The log-slop generator can build Spanish rows and openers inside structured lines (log-slop v7, not published). A chatter-tagger trained on it missed the release bar and was not released; the model stays at v2 (#88).

### Removed
- `h.go`, a stray file at the repository root.

## [1.0.0] - 2026-12-05

The first stable release. Spec version 1 is frozen: within 1.x, the output for every conformance case stays the same in every package (see GOVERNANCE.md). No output changes from 0.11.0.

### Added
- Spec version 1 is frozen from 1.0.0 (GOVERNANCE.md, "What 1.0 freezes"): within 1.x the meaning of `spec/`, the defaults and the expected output of every released conformance case stay the same. `scripts/check_frozen.py` checks it in CI against the last release tag, and an intended fix to an existing output is listed in `spec/output-changes.json`. The planned `ruleset` setting is dropped: pinning the major version keeps the output.
- A documentation site at https://slopdam.github.io/slopdam/, in English and Korean, built by `scripts/gen_site.py` with the standard library only and published by `pages.yml`. Its rule reference is generated from `spec/rules.json`: every rule in the order it runs, with its level, what it matches and what each profile makes of it (from `docs/RULES.md` and `RULES.ko.md`), its pattern, and up to three conformance cases as examples. CI fails when the rule tables in `docs/` and the spec disagree.
- Conformance cases for non-breaking and ideographic spaces and for the `strict` level.
- The emoji ranges are generated from Unicode 17.0 `emoji-data.txt` (`scripts/data/`, under the Unicode License V3) by `scripts/emoji_ranges.py`: every Extended_Pictographic character except text symbols that logs use (`©`, `®`, `™` and ten arrows), the dingbat, shape and symbol blocks that the table already covered (check marks, stars, ballot boxes), and the emoji components. `scripts/gen_spec.py --check` fails in CI when `rules.py` and the file disagree. The only change to the set is U+1FC00 to U+1FFFD, which Unicode reserves for future emoji; no assigned character is added or dropped, and no expected output changes. Two conformance cases pin the behavior (`✓ ★ ☐` removed, `© ™ ®` kept).
- `rust/`: the Rust crate `slopdam`, a port of the engine on `fancy-regex` with `clean`, `clean_level` and `findings`. With the `tracing` feature, `slopdam::tracing::CleanFields` cleans each event's message in `tracing_subscriber::fmt`. It passes every conformance case and matches Python on 40,000 random inputs (outputs and findings). CI runs fmt, clippy and the tests; `rust-v*` tags publish to crates.io (`release-rust.yml`). Released as rust-v0.1.0.

### Changed
- The Rust conformance test also checks that each expected output is stable on a second pass, like the other ports, and fails in CI when `spec/` is missing instead of skipping.
- `go/vet` requires the core module at go/v0.6.0, so its suggested fixes match slopdam 0.11.0 (a removed dash keeps the space between words, #70). Released as go/vet/v0.5.0.

## [0.11.0] - 2026-11-29

### Output changes
- `dash.run`: removing a dash no longer runs the words around it together. `Status: — pending` used to become `Status:pending` and `결과: ㅡ 없음` became `결과:없음`; now one space stays (`Status: pending`) when there was a space next to the dash and text follows on both sides. Before `,` `.` `)` and other closing punctuation, or after an opening bracket or quote, nothing stays as before (`done —, next` is `done, next`). The spec gains `dash_tight_before` and a conformance group, `dash-gap`; no existing expected output changes. JavaScript, Go and Java match Python on 40,000 random inputs.

### Added
- `vscode/`: a VS Code extension on @slopdam/core. It checks the string literals of log and print calls, each on its own, shows each trace as a diagnostic with the rule ID, and offers quick fixes for one finding or the whole file, plus a command to clean selected text. Settings for profile, level, inline dash, scope and languages. Tested by the string scanner's unit tests in CI and by tests that run inside VS Code locally. Released with `vscode-v*` tags to the Visual Studio Marketplace and Open VSX once their tokens are set (`release-vscode.yml`).

### Changed
- `go/vet` requires the core module at go/v0.5.0, so its findings match slopdam 0.10.0 (identifier ranges and empty cells, #65). Released as go/vet/v0.4.0.

## [0.10.0] - 2026-11-28

### Output changes
- `dash.run`, two cases found on real projects. A dash between a digit and a short identifier with a number is a range: `H1–H5` becomes `H1~H5` (`dev`: `H1-H5`), not `H1: H5`; so do `v1–v3` and `Q1–Q4`. A single dash used as an empty cell, after column padding (two spaces or a tab), a `|` or a format placeholder `}` and before the end of the line, a `|` or a tab, becomes an ASCII `-` instead of disappearing: `{name:<15} –` becomes `{name:<15} -`, `| – |` becomes `| - |`. A dash hanging off a sentence (`완료 ㅡ`, `Done —`) is still removed. The spec gains `dash_range_after` and a conformance group, `dash-meaning`; no existing expected output changes. JavaScript, Go and Java match Python on 40,000 random inputs.

## [0.9.1] - 2026-11-28

### Fixed
Found by running `slopdam check` on real projects written with AI coding tools: 85% of its findings came from build output, and it missed about 4 in 10 log messages with traces.
- In a directory, `check` and `fix` skip files git ignores (when the directory is in a git work tree), build and cache folders of common tools (`.next`, `.nuxt`, `.svelte-kit`, `.turbo`, `.output`, `.vercel`, `.cache`, `coverage`, ...) and minified or bundled files. Files named on the command line are still checked.
- JavaScript, TypeScript and Go: a template literal or raw string (`` `...` ``) in a log call is checked. It used to be taken for markdown inline code and skipped, so `` console.log(`✅ ${n} saved`) `` went unreported.
- Python: strings inside the message are checked and fixed, not only a string passed directly: both sides of `+`, the left of `%`, the string before `.format()`, both branches of a conditional, and the arguments of a plain function such as `tr(...)`, `_(...)` or `gettext(...)`. Method calls (`", ".join(...)`), subscripts and keyword arguments are still left alone.
- Python: a string that is nothing but a symbol (`"✓ " if ok else "✗ "`, `print("✓", result)`) is left alone, since the symbol is the whole message and removing it would lose what it says.
- A line is no longer taken for a log call because of `login(`, `logout(`, `logo` or a `console.` inside a string (`"console.example.com"`); `console` counts only as `console.log(`, `.info(`, `.warn(`, `.error(`, `.debug(` or `.trace(`.

### Added
- The chatter model runs in the browser demo: `onnx/model_int8.onnx` on the Hub (129 MB, int8) with `hf/space/chatter.js` as tokenizer, guard and rebuild, off until you turn it on. `hf/model/export_onnx.py` makes the file and `hf/model/js_parity.py` checks the JavaScript against `slopdam.chatter`. On log-slop test the int8 model matches the PyTorch one on 4,551 of 4,552 lines (#38).
- `scripts/bench_lines.py` times each of log-slop's 5,000 test lines in Python, JavaScript and Go (median, p95, p99, lines per second), and the chatter model with `--chatter`; the README has the numbers from an Apple M5.
- `claude-plugin/`: a Claude Code plugin, listed by `.claude-plugin/marketplace.json` at the repository root (`/plugin marketplace add slopdam/slopdam`, then `/plugin install slopdam@slopdam`). A `PostToolUse` hook runs `slopdam check` on each source file Claude writes or edits and passes the findings to Claude as context, without blocking or changing the file; a skill, `clean-log-messages`, covers writing plain log messages and using `check`, `fix` and `clean`. It uses the project's slopdam settings and needs slopdam installed.

### Changed
- `go/vet` requires the core module at go/v0.4.0, so its findings match slopdam 0.9.0, including the known openers `tone.chatty` removes at the `strong` level (#36). Released as go/vet/v0.3.0.

## [0.9.0] - 2026-11-28

### Added
- `pip install "slopdam[chatter]"` adds the optional chatter model ([slopdam/chatter-tagger](https://huggingface.co/slopdam/chatter-tagger)) for the openers no rule lists: `slopdam.chatter.strip(lines)` and `slopdam clean --chatter` run the rules, then the model with its guard. The model is downloaded on first use at a pinned revision and is off by default; without the extra, `--chatter` exits 2 with the install command. The core package still has no runtime dependencies (#37).

### Output changes
- At the `strong` level, `tone.chatty` removes a known opener at the start of a line when more text follows: about 80 phrases in English, Korean, Japanese and Chinese (`Great news!`, `Heads up:`, `Here's the summary:`, `살펴보겠습니다.`, `좋은 소식입니다!`, `さて、`, `好消息！`). The next word is capitalized when it is a plain lowercase word with a vowel, so `Heads up: cache warmed` becomes `Cache warmed` while `npm` and `k8s-node-01` keep their case. A line start may have indentation, a list marker, a heading marker or dev's `[OK]` tag. `basic` output does not change; the existing report-only `tone.chatty` rule still flags chatty phrases anywhere. The spec gains the `opener` function and a conformance group, `chatty`, with look-alike lines that must not change (`Great Lakes shard`, `Finally block ran`, `FYI-bot`, `결론 필드가`, `状態：OK`). On 20,000 random inputs at `strong`, JavaScript, Go and Java match Python exactly (#36).

### Changed
- `go/vet` requires the core module at go/v0.3.0 instead of v0.1.0, so its findings and suggested fixes match slopdam 0.8.0: the structured-output fixes (#40), the quote fix (#43) and full-width punctuation kept on Chinese and Japanese lines (#49). Released as go/vet/v0.2.0.

## [0.8.0] - 2026-11-28

### Output changes
- Chinese and Japanese lines keep their full-width punctuation. `width.fullwidth` used to turn `处理完成，共 42 条记录。` into `处理完成,共 42 条记录。` and `注意：` into `注意:`, mixing the two widths on one line. A line with kana or CJK ideographs is now left as written; Korean and English lines still get ASCII. The spec gains `charsets.han_kana` and a conformance group, `cjk`. On 20,000 random inputs, JavaScript, Go and Java match Python exactly. Found while adding Japanese and Chinese to log-slop (#35).

## [0.7.0] - 2026-11-28

### Output changes
- A curly double quote inside a double-quoted string becomes `\"`, so JSON lines and logfmt messages stay valid: `{"msg":"from “analytics”"}` becomes `{"msg":"from \"analytics\""}` instead of breaking the JSON. Outside a string it still becomes `"`. Found while building structured log data for log-slop (#34).
- Structured output is left intact (#40). Found while building structured log data for log-slop (#34). In every port:
  - Only lines a rule changed are tidied. A line with no trace keeps its spacing, so aligned columns such as `kubectl get pods` output and tables are no longer squeezed (`NAME      READY` used to become `NAME READY`).
  - A dash run that touches a table edge (`+ |` or a box-drawing corner or junction) is kept: `+------+`, `|------|` and `┌─────┬─────┐` used to lose their dashes.
  - The value of a logfmt key ending in `msg`, `message` or `error` is cleaned: `msg="✅ Saved — done"` becomes `msg="Saved: done"`. Other `key=value` values stay protected.
  - No space is left before a closing quote when a trace at the end of a quoted string is removed: `{"msg":"Saved 🎉"}` becomes `{"msg":"Saved"}`, not `{"msg":"Saved "}`.
  - `md.fence` no longer consumes the line break after a fence; the empty line it leaves is dropped as before, so the output is the same.
- The spec's `tidy` block gains `scope` and `quote_space`. A new conformance group, `structured`, covers tables, aligned columns, logfmt, JSON lines, stack traces and diffs. On 20,000 random inputs, JavaScript, Go and Java match Python exactly.

### Fixed
- `go/vet` v0.1.0 was tagged on the commit before its `go.mod` dropped the `replace` directive, so `go install .../slopdamvet@v0.1.0` refused it. v0.1.1 is the first installable version, and `go.mod` retracts v0.1.0 so `@latest` never picks it.

## [0.6.0] - 2026-11-25

### Added
- `java/`: the Java library `io.github.slopdam:slopdam` (Java 11+, no dependencies) with `Sanitizer.clean` and `findings`, plus `slopdam-logback` and `slopdam-log4j2`, which add a `%slopdam` pattern converter with a profile per appender. It passes every conformance case, and on 20,000 random inputs it matched the Python package exactly. CI runs it on Java 17 and 21.
- `go/`: the Go module `github.com/slopdam/slopdam/go`, with `Clean`, `Sanitizer.Clean`, `CleanLevel` and `Findings`. It passes every conformance case, and on 20,000 random inputs it matched the Python package exactly. CI runs it on Go 1.22 and the current release and checks that `spec_data.go` matches `spec/rules.json`. Module versions are tagged `go/v*`. `slopdam.NewHandler` wraps a `log/slog` handler and cleans record messages; it passes the standard `slogtest` checks. `go/vet` (its own module) is a `go/analysis` analyzer with suggested fixes, run as `slopdamvet` or `go vet -vettool`.
- Logo (`docs/assets/logo.svg`, `logo.png`, and a square `avatar.png` for the GitHub and npm avatars), shown at the top of the READMEs.

### Fixed
- `slopdam fix` repeats its edits until the string stops changing, so one run is enough when removing a trace exposes another: `"‒• 항목"` used to become `"• 항목"` and needed a second run to reach `"- 항목"`. Found by the Go analyzer's fuzz run.

## [0.5.0] - 2026-11-24

### Added
- `js/`: `@slopdam/core`, the JavaScript and TypeScript package, in this repository. It reads `spec/` directly and passes every conformance case in its ESM and CommonJS builds; CI runs it on Node.js 20, 22 and 24. npm releases use `js-v*` tags. It includes pino (`@slopdam/core/pino`) and winston (`@slopdam/core/winston`) integrations and an ESLint rule (`@slopdam/core/eslint`). See `js/CHANGELOG.md`.
- `spec/rules.json` now holds every constant a port needs: `charsets.hangul_choseong`, `dash_word_before` and `dash_word_after` for `dash_run`, and `tidy` (the space-collapsing pattern and the pass limit). Found while writing the JavaScript port.

### Output changes
- A dash next to a quote is judged as sitting between words: `A — "B"` becomes `A: "B"` (`A - "B"` in `dev`) instead of `A"B"`, and `“A” — B` becomes `"A": B`. Quotes (`" ' “ ” ‘ ’`) join the brackets and `%` in `dash_word_before` and `dash_word_after`. Found by the ESLint rule's tests.

## [0.4.1] - 2026-11-24

### Added
- README demo recording and screenshots in English and Korean, made from real runs on a sample project by `scripts/demo/make_demo.py`.

### Fixed
- `PlainFilter` on one handler no longer changes what the next handler sees. With the README setup (reader on the console, dev in the file), the file used to get the reader text, without `[OK]` tags. On Python 3.12+ the filter gives its handler a cleaned copy; before 3.12 it keeps the original message for `PlainFilter` and `PlainFormatter` on later handlers.

## [0.4.0] - 2026-11-24

### Added
- `slopdam check -` checks text from stdin; `--stdin-filename NAME` checks it as if it were that file.
- structlog processor (`slopdam.integrations.structlog.SlopdamProcessor`) and loguru patcher (`slopdam.integrations.loguru.SlopdamPatcher`). Neither library is a dependency.
- Property-based tests (Hypothesis) for idempotency, protected spans and finding spans, and `scripts/bench.py`, shown in the CI job summary.
- `test` extra: `pip install -e ".[test]"` installs everything the test suite uses.
- Conformance cases for the bugs below.

### Fixed
- `clean()` raised `IndexError` when the input already contained a character from the private-use range U+F0000 to U+FFFFD. Such characters are now kept as they are.
- `clean()` was not always idempotent. Removing one trace could expose another that an earlier rule would have caught (`‒•`, `‒# x`), `\r` and other line separators were not treated as line ends by the rules, and an indented line after an empty first line kept its indentation. `clean()` now normalizes line breaks and repeats until the text stops changing. Lines with nothing to clean take the same time as before; lines with traces take about twice as long (one more pass to confirm).
- Spaces inside protected spans (inline code, quoted `key=value` values) are no longer collapsed.

### Output changes
- `dash.hyphen` and `dash.wave` run before the markdown rules, so `‐‐‐` on its own line is removed like `---` (it used to become `---`).

## [0.3.0] - 2026-11-24

### Added
- `spec/`: a language-neutral rule catalog (`rules.json`) and conformance cases (`conformance.json`) that every implementation must pass. Both are generated from the Python source with `scripts/gen_spec.py` and checked in CI.
- GitHub Action: `uses: slopdam/slopdam@v0.3.0` runs `slopdam check` and shows findings as pull request annotations.
- `check --format github` (workflow annotations) and `--format sarif` (code scanning).
- `py.typed`, so type checkers use slopdam's type hints.
- The pre-commit hook also checks Rust, Ruby, PHP and Swift files, matching the CLI.
- ROADMAP.md: plan for JavaScript, Go, JVM and Rust packages built on the spec.

## [0.2.0] - 2026-11-23

### Added
- `reader` (default) and `dev` profiles, and `basic`, `strong` and `strict` levels.
- Context-aware handling of 25 dash-like characters, including the Hangul `ㅡ` (U+3161, U+FFDA, U+1173).
- Protected spans: URLs, inline code, `key=value` values and paths.
- `dev` status tags (`[OK]`, `[FAIL]`, `[WARN]`), omitted when the log level already says the same thing.
- Rule IDs, disabling by ID or group, `# slopdam: ignore[...]`, `check --format json`, `--dash-inline`.
- `slopdam fix`: rewrites string arguments of log and print calls in Python files (or every string with `--scope strings`) using the syntax tree. Keeps quotes, prefixes, escapes, f-string expressions and placeholders, and writes only code that compiles. `--diff` previews.
- Configuration in `slopdam.toml` or `[tool.slopdam]` in `pyproject.toml` (profile, level, disable, dash.inline, lint.scope/include/exclude), plus `--config` and `SLOPDAM_CONFIG`. Uses `tomllib` on Python 3.11+ and a built-in subset parser before that.
- `check --scope strings`: checks Python string literals instead of lines.
- Exit code `2` for usage and configuration errors.
- MIT license, contribution guide (DCO), code of conduct, security policy and governance, in English and Korean.

### Output changes
- `md.emphasis` no longer treats `__x__` as bold. It used to suggest removing `__name__` in `logging.getLogger(__name__)`. Only `**x**` is handled.
- `check` on Python files (default `log-calls` scope) reads the string arguments of log calls from the syntax tree instead of whole lines. Results now match `fix`: a dash next to a placeholder such as `%s` and a status emoji at the start of a string are judged correctly. Other languages are still checked line by line.
- Removing an emoji also removes the spaces right after it, so `a\n⚠️ b` becomes `a\nb` instead of `a\n b`. Indentation and the space after a keycap (`1️⃣`) are kept.
- Linter suggestions match the cleaned output: rules are applied in the same order as `clean()`. For example, in `**저장 완료** ㅡ 다음` the suggestion for `ㅡ` is now `: ` instead of removal. Characters inside protected spans are no longer reported.
- A dash inside a sentence becomes `: ` instead of ` - ` in the `reader` profile (`완료 — 다음` becomes `완료: 다음`). Use `--profile dev` or `--dash-inline hyphen` for the previous result.
- `ㅡㅡ` is removed (it used to be kept).
- `!` right after Hangul becomes `.` by default (it used to require the `ko` preset).
- The `default`, `ko` and `strict` presets are replaced by profiles and levels.

## [0.1.0]

### Added
- Rule engine, Python `logging` formatter and filter, `check` and `clean` commands, pre-commit hook.
