<p align="center">
  <img src="https://raw.githubusercontent.com/slopdam/slopdam/main/docs/assets/logo.png" alt="slopdam logo: tangled lines held back by a dam, straight lines flowing out" width="140">
</p>

<h1 align="center">slopdam for Rust</h1>

<p align="center"><i>The Rust port of <a href="https://github.com/slopdam/slopdam">slopdam</a>: em dashes, emoji, separator lines and markdown stay out of your logs.</i></p>

<p align="center"><b>English</b> | <a href="https://github.com/slopdam/slopdam/blob/main/rust/README.ko.md">한국어</a></p>

The `slopdam` crate removes the traces AI coding tools leave in log messages and console output: em dashes and look-alike lines (including the Korean `ㅡ`), decorative emoji, separator lines, markdown bold, curly quotes and invisible characters. It gives exactly the same output as slopdam in Python, JavaScript, Go and Java, because all of them are tested against the same [conformance cases](https://github.com/slopdam/slopdam/blob/main/spec/README.md).

```text
input : ✅ **Saved** — 3 rows processed 🎉
reader: Saved: 3 rows processed
dev   : [OK] Saved - 3 rows processed
```

- `reader` (default): plain text for people, such as CLI messages, alerts and reports.
- `dev`: grep-friendly text for log files and collectors. Status emoji become `[OK]`, `[FAIL]` and `[WARN]` instead of disappearing.

## Install

Rust 1.80 or later.

```bash
cargo add slopdam                      # the cleaner
cargo add slopdam --features tracing   # also the tracing-subscriber field formatter
```

## Use

```rust
use slopdam::{Options, Sanitizer, LEVEL_ERROR};

assert_eq!(slopdam::clean("✅ **Saved** — 3 rows 🎉"), "Saved: 3 rows");
assert_eq!(slopdam::clean("✅ **저장 완료** ㅡ 3건 처리했습니다! 🎉"), "저장 완료: 3건 처리했습니다.");

let dev = Sanitizer::new(&Options { profile: "dev".into(), ..Default::default() }).unwrap();
assert_eq!(dev.clean("✅ Upload done — 3 files"), "[OK] Upload done - 3 files");
assert_eq!(dev.clean_level("❌ Upload failed", Some(LEVEL_ERROR)), "Upload failed"); // the level already says it

let found = dev.findings(r#"log.info("🚀 Started — ok")"#);
let spans: Vec<_> = found.iter().map(|f| (f.rule_id.as_str(), f.start, f.end)).collect();
assert_eq!(spans, [("emoji.pictograph", 10, 15), ("dash.run", 22, 27)]); // byte offsets
```

| Option | Values | Default |
|---|---|---|
| `profile` | `"reader"`, `"dev"` | `"reader"` |
| `level` | `"basic"`, `"strong"` (also removes Korean filler words and known chatty openers), `"strict"` (also reports any non-ASCII symbol) | `"basic"` |
| `disable` | rule IDs or groups, such as `vec!["emoji".into()]` or `vec!["dash.run".into()]` | none |
| `dash_inline` | what an inline dash becomes in `reader`: `"colon"`, `"comma"`, `"hyphen"`, `"space"` | `"colon"` |

A `Sanitizer` compiles nothing per call; the rules are compiled once per process. It is `Send` and `Sync`.

## tracing

With the `tracing` feature, `slopdam::tracing::CleanFields` is a field formatter for `tracing_subscriber::fmt`. It writes each event's message cleaned and the other fields as they are. The event itself is not changed, so other layers still see the original.

```rust,ignore
use slopdam::tracing::CleanFields;

tracing_subscriber::fmt().fmt_fields(CleanFields::default()).init();
tracing::info!(rows = 3, "✅ **Saved** — done 🎉");
// INFO app: Saved: done rows=3
```

`CleanFields::new(sanitizer)` takes any `Sanitizer`, such as the dev profile for log files.

## How it stays in step

The rules are not written in Rust. They come from slopdam's language-neutral spec (`src/spec.json`, a copy of the repository's `spec/rules.json`), and only the context-dependent actions are code. The tests run every conformance case, and on 40,000 random inputs the output and the findings match the Python reference exactly.

Apache-2.0. See the [main repository](https://github.com/slopdam/slopdam) for the rules, other languages and the linter.
