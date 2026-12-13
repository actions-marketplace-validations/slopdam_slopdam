# Roadmap

[English](ROADMAP.md) | [한국어](ROADMAP.ko.md)

slopdam keeps AI-generated traces out of logs and screens, in every language a team uses. This page says where the project is going and in what order. Dates are not promised; milestones ship when their checklist is done. Discussion and proposals are welcome in issues.

## The concept, in every language

Every implementation keeps the same four ideas:

1. **One engine, two profiles.** Detection is shared; `reader` writes plain text for people, `dev` writes text that is easy to grep and parse.
2. **Two places to stop slop.** At runtime, a formatter for the language's loggers cleans what is printed. Before merge, a linter finds traces in source code and fixes what it safely can.
3. **Deterministic and conservative.** The same input and settings always give the same output, cleaning twice changes nothing, and dates, flags, URLs, paths, code and CJK text are left alone. The rules use no model and no network; the one model ([chatter-tagger](https://huggingface.co/slopdam/chatter-tagger), for chatty openers no word list can cover) is optional, off by default, only deletes, and every deletion passes a fixed guard.
4. **No runtime dependencies** in the core package of each language, except where the standard library cannot run the spec: Go uses regexp2, because its `regexp` has no lookbehind or back references.

## How other languages stay consistent

```
slopdam/ (this repository)
  ├── spec/    rule catalog + conformance cases
  ├── src/     Python    slopdam            reference implementation, CLI, pre-commit, GitHub Action
  ├── js/      JS/TS     @slopdam/core      0.5
  ├── go/      Go        slopdam            0.6
  ├── java/    JVM       slopdam            0.6
  └── rust/    Rust      slopdam (crate)    0.8
```

- [spec/](spec/README.md) defines the behavior without reference to Python. A port is correct when it passes every case in `spec/conformance.json`, and its CI runs those cases.
- Every port lives in this repository, in its own folder with its ecosystem's own build, test and release tools. It reads `spec/` directly, so a rule change and its effect on every language are reviewed and tested in one pull request.
- Each package is released on its own tags (`v0.x` for Python, `js-v0.x` for JavaScript).
- New rules land in the spec first, with conformance cases. Ports follow by passing the new cases.
- Until a native package exists, any language can use the CLI: `slopdam check` for source code, `slopdam clean` in a pipe for output, plus the pre-commit hook and GitHub Action.

## Planned packages

| Language | Package | Runtime integration | Lint integration |
|---|---|---|---|
| Python | `slopdam` (PyPI) | `logging`; structlog and loguru next | `slopdam check` and `fix`, pre-commit, GitHub Action |
| JavaScript, TypeScript | `@slopdam/core` (npm) | pino, winston | ESLint rule (`@slopdam/core/eslint`) |
| Go | `github.com/slopdam/slopdam/go` | `slog.Handler`, zap core | `go vet` analyzer |
| Java, Kotlin | `io.github.slopdam:slopdam` (Maven Central) | Logback and Log4j 2 `%slopdam` converters | CLI |
| Rust | `slopdam` (crates.io) | `tracing` field formatter | CLI |
| Any | CLI | `slopdam clean` in a pipe | CLI, pre-commit, GitHub Action |

## Milestones

### 0.3: language-neutral foundation (released)

- [x] Spec: rule catalog and conformance cases generated from the reference implementation and checked in CI
- [x] GitHub Action (`uses: slopdam/slopdam@v0.3.0`)
- [x] `check --format github` (pull request annotations) and `--format sarif` (code scanning)
- [x] Type information (`py.typed`) and package build checks in CI

### 0.4: Python integrations and rule quality (released)

- [x] structlog and loguru adapters
- [x] Property-based tests (idempotency, protected spans) and a benchmark in CI
- [x] `slopdam check -` to lint text from stdin, for editors and other tools

### 0.5: JavaScript and TypeScript (released: slopdam 0.5.0 on PyPI, @slopdam/core 0.2.0 on npm)

- [x] `@slopdam/core` in [js/](js/README.md) passing every conformance case (Node.js 20+, ESM and CommonJS)
- [x] First npm release (`js-v0.1.0`)
- [x] pino and winston integrations (`@slopdam/core/pino`, `@slopdam/core/winston`)
- [x] ESLint rule `slopdam/no-slop` (`@slopdam/core/eslint`): string arguments of log calls, with autofix

### 0.6: Go and the JVM (released: Go module 0.1.0, Java 0.1.0, slopdam 0.6.0, @slopdam/core 0.2.1)

- [x] Go module ([go/](go/README.md)) passing every conformance case
- [x] `log/slog` handler (`slopdam.NewHandler`)
- [x] `go vet` analyzer with suggested fixes (`slopdamvet`)
- [x] Java library ([java/](java/README.md)) passing every conformance case, with `%slopdam` converters for Logback and Log4j 2

### 0.7: data and the chatter model (done; slopdam 0.7.0 and @slopdam/core 0.3.0 ship steps 1a and 1b, slopdam 0.8.0 and @slopdam/core 0.4.0 step 2a, slopdam 0.9.0 and @slopdam/core 0.5.0 steps 3 and 4)

The [log-slop](https://huggingface.co/datasets/slopdam/log-slop) dataset and the [chatter-tagger](https://huggingface.co/slopdam/chatter-tagger) model are on Hugging Face. This milestone makes the data closer to real logs, moves what can be a rule into the rules, and makes the model usable where slopdam runs.

- [x] 1. log-slop v5: structured and multi-line logs (JSON lines, logfmt, stack traces, tables) ([#34](https://github.com/slopdam/slopdam/issues/34))
- [x] 1a. Structured output in the engine: aligned columns and tables kept, logfmt messages cleaned, in the spec and every port ([#40](https://github.com/slopdam/slopdam/issues/40))
- [x] 1b. Curly quotes inside JSON and logfmt strings become `\"`, so the line stays valid ([#43](https://github.com/slopdam/slopdam/pull/43))
- [x] 2a. Chinese and Japanese lines keep full-width punctuation (`，：！`), in the spec and every port
- [x] 2. log-slop v6: Japanese and Chinese messages, and a handwritten gold set in four languages ([#35](https://github.com/slopdam/slopdam/issues/35))
- [x] 3. Known openers as a rule: a larger `tone.chatty` list with a fix at the `strong` level, in the spec and every port ([#36](https://github.com/slopdam/slopdam/issues/36))
- [x] 4. `slopdam[chatter]`: the chatter model from Python and `slopdam clean --chatter`, off by default ([#37](https://github.com/slopdam/slopdam/issues/37))
- [x] 5. The chatter model in the browser demo (ONNX) ([#38](https://github.com/slopdam/slopdam/issues/38))
- [x] 6. chatter-tagger v2, trained on v6 (v5 plus Japanese and Chinese), released after meeting the bar on a new blind handwritten set (set 7) ([#39](https://github.com/slopdam/slopdam/issues/39))

### 0.8: Rust and editors

- [x] Rust crate with a `tracing` field formatter (`rust/`)
- [x] Claude Code plugin: a hook that checks every file Claude writes or edits, and a skill (`claude-plugin/`)
- [x] VS Code extension (`vscode/`), on the [Visual Studio Marketplace](https://marketplace.visualstudio.com/items?itemName=slopdam.slopdam); Open VSX to follow

### 1.0: stable (released: slopdam 1.0.0)

- [x] Emoji ranges generated from Unicode `emoji-data.txt` instead of a hand-written table, so the spec is complete before it is frozen (checked in CI)
- [x] Spec version 1 frozen; output changes only in major versions (from slopdam 1.0.0, checked in CI by `scripts/check_frozen.py`)
- [x] Every port passes the full conformance suite in CI: Python, JavaScript (ESM and CommonJS), Go, Java and Rust run every case for both profiles and check that the output is stable on a second pass
- [x] Documentation site with a rule reference generated from the spec ([slopdam.github.io/slopdam](https://slopdam.github.io/slopdam/), `scripts/gen_site.py`)

### 1.x: where slopdam meets agents (released: slopdam 1.1.0 and @slopdam/core 0.8.0 ship steps 1.1 to 1.3, slopdam 1.2.0 step 1.4)

Every 1.x step keeps the promise of 1.0: no change to the output of any released conformance case. The rules stay deterministic, and anything that uses a model is optional and off by default.

- [x] 1.1 MCP server: `slopdam mcp` serves `clean` and `check` to agents and editors over the Model Context Protocol (stdio, standard library only) ([#84](https://github.com/slopdam/slopdam/issues/84))
- [x] 1.1 Streaming filter: clean model output as it streams, one finished line at a time, in Python (`slopdam.stream`) and JavaScript (`@slopdam/core/stream`) ([#85](https://github.com/slopdam/slopdam/issues/85))
- [x] 1.2 `slopdam fix --verify`: refuse a fix that changes anything but the text inside string literals, checked on the syntax tree for Python and on the token stream for the other languages ([#86](https://github.com/slopdam/slopdam/issues/86))
- [x] 1.3 `slopdam report`: how many traces a codebase has per 1,000 lines, by rule and by folder, as text, JSON or Markdown for a CI summary. It counts findings; it does not score quality ([#87](https://github.com/slopdam/slopdam/issues/87))
- [x] 1.4 chatter-tagger v3: more log formats and languages, released only after it meets the bar on a new blind handwritten set, still optional ([#88](https://github.com/slopdam/slopdam/issues/88))

## Out of scope

- Deciding whether a text was written by AI. That cannot be done reliably, and slopdam does not need to know.
- Rewriting sentences with a language model. The rules are deterministic, and the optional chatter model can only delete an opener at the start of a line.
- Judging whether code or text is correct or good. slopdam reports traces it can name and explain; correctness, complexity and style belong to tests and other linters.

## How to help

- Report a trace slopdam misses, or a change it should not have made, with the issue templates. Each confirmed case becomes a conformance case.
- Start a port: open an issue to claim a language, then implement the spec in a new folder until `conformance.json` passes.
- Read [CONTRIBUTING.md](CONTRIBUTING.md) first; every commit needs a DCO sign-off.
