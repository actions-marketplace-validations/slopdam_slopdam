// SPDX-License-Identifier: Apache-2.0
//! Strip the traces AI coding tools leave in log messages: em dashes and the Korean `ㅡ`, emoji,
//! separator lines, markdown bold, curly quotes and invisible characters.
//!
//! This is the Rust port of [slopdam](https://github.com/slopdam/slopdam). Rules, character sets
//! and their order come from the repository's language-neutral spec; only the context-dependent
//! actions are written here, following `spec/README.md` step by step. The output is the same as
//! slopdam in Python, JavaScript, Go and Java.
//!
//! ```
//! assert_eq!(slopdam::clean("✅ **Saved** — 3 rows 🎉"), "Saved: 3 rows");
//!
//! let dev = slopdam::Sanitizer::new(&slopdam::Options { profile: "dev".into(), ..Default::default() }).unwrap();
//! assert_eq!(dev.clean("✅ Upload done — 3 files"), "[OK] Upload done - 3 files");
//! ```

mod pyregex;

// The README examples run as doctests.
#[cfg(doctest)]
#[doc = include_str!("../README.md")]
pub struct ReadmeDoctests;
#[cfg(feature = "tracing")]
pub mod tracing;

use fancy_regex::{Captures, Regex};
use pyregex::{compile, is_alnum, is_digit, is_space, py_rstrip, py_strip, splitlines};
use serde::Deserialize;
use std::collections::HashMap;
use std::sync::LazyLock;

/// Log levels on Python's logging scale, used to drop a dev status tag the level already says.
pub const LEVEL_DEBUG: i32 = 10;
pub const LEVEL_INFO: i32 = 20;
pub const LEVEL_WARNING: i32 = 30;
pub const LEVEL_ERROR: i32 = 40;
pub const LEVEL_CRITICAL: i32 = 50;

#[derive(Deserialize)]
struct ActionSpec {
    kind: String,
    #[serde(default)]
    value: String,
    #[serde(default)]
    name: String,
}

#[derive(Deserialize)]
struct RuleSpec {
    id: String,
    level: String,
    description: String,
    pattern: String,
    flags: Vec<String>,
    actions: HashMap<String, ActionSpec>,
}

#[derive(Deserialize)]
struct Charsets {
    status: HashMap<String, String>,
    hangul_choseong: String,
    han_kana: String,
}

#[derive(Deserialize)]
struct Tidy {
    multi_space: String,
    quote_space: String,
    max_passes: usize,
}

#[derive(Deserialize)]
struct Spec {
    spec_version: u32,
    profiles: Vec<String>,
    levels: Vec<String>,
    dash_inline: HashMap<String, String>,
    default_dash_inline: String,
    protected_spans: String,
    charsets: Charsets,
    dash_word_before: String,
    dash_word_after: String,
    dash_range_after: String,
    dash_tight_before: String,
    tidy: Tidy,
    status_redundant_at: HashMap<String, String>,
    rules: Vec<RuleSpec>,
}

struct Compiled {
    spec: Spec,
    rules: Vec<Regex>,
    protect: Regex,
    multi_space: Regex,
    quote_space: Regex,
    choseong: Regex,
    id_after: Regex,
    han_kana: Regex,
    status_of: HashMap<char, String>,
}

static SPEC: LazyLock<Compiled> = LazyLock::new(|| {
    let spec: Spec = serde_json::from_str(include_str!("spec.json")).expect("slopdam: bad embedded spec");
    let rules = spec.rules.iter().map(|r| compile(&r.pattern, &r.flags)).collect();
    let status_of = spec
        .charsets
        .status
        .iter()
        .flat_map(|(tag, chars)| chars.chars().map(move |c| (c, tag.clone())))
        .collect();
    Compiled {
        rules,
        protect: compile(&spec.protected_spans, &[]),
        multi_space: compile(&spec.tidy.multi_space, &[]),
        quote_space: compile(&spec.tidy.quote_space, &[]),
        choseong: Regex::new(&format!("^[{}]$", spec.charsets.hangul_choseong)).unwrap(),
        id_after: Regex::new(&format!("^(?:{})", spec.dash_range_after)).unwrap(),
        han_kana: Regex::new(&format!("[{}]", spec.charsets.han_kana)).unwrap(),
        status_of,
        spec,
    }
});

/// The version of slopdam's spec this crate implements.
pub fn spec_version() -> u32 {
    SPEC.spec.spec_version
}

const PUA: u32 = 0xF0000;

fn is_pua(c: char) -> bool {
    (0xF0000..=0xFFFFD).contains(&(c as u32))
}

struct Ctx {
    profile: String,
    dash_inline: String,
    levelno: Option<i32>,
}

type Function = fn(&Captures, &str, &Ctx) -> String;

#[derive(Clone)]
enum Action {
    Replace(String),
    Function(Function),
}

fn group<'t>(m: &Captures<'t>, n: usize) -> &'t str {
    m.get(n).map_or("", |g| g.as_str())
}

fn level_number(name: &str) -> Option<i32> {
    match name.to_ascii_uppercase().as_str() {
        "CRITICAL" | "FATAL" => Some(LEVEL_CRITICAL),
        "ERROR" => Some(LEVEL_ERROR),
        "WARNING" | "WARN" => Some(LEVEL_WARNING),
        "INFO" => Some(LEVEL_INFO),
        "DEBUG" => Some(LEVEL_DEBUG),
        _ => None,
    }
}

fn wordish(c: char, extra: &str) -> bool {
    is_alnum(c) || extra.contains(c) || is_pua(c)
}

fn line_bounds(text: &str, at: usize) -> (usize, usize) {
    let start = text[..at].rfind('\n').map_or(0, |i| i + 1);
    let end = text[at..].find('\n').map_or(text.len(), |i| at + i);
    (start, end)
}

fn function(name: &str) -> Option<Function> {
    let f: Function = match name {
        // Chinese and Japanese write this punctuation full width, so a line with kana or CJK
        // ideographs keeps it; elsewhere it becomes ASCII.
        "fullwidth" => |m, text, _| {
            let whole = m.get(0).unwrap();
            let (a, b) = line_bounds(text, whole.start());
            if SPEC.han_kana.is_match(&text[a..b]).unwrap_or(false) {
                return whole.as_str().to_string();
            }
            whole
                .as_str()
                .chars()
                .map(|c| {
                    if ('\u{FF01}'..='\u{FF5E}').contains(&c) {
                        char::from_u32(c as u32 - 0xFEE0).unwrap()
                    } else {
                        c
                    }
                })
                .collect()
        },
        "unwrap" => |m, _, _| group(m, 1).to_string(),
        // Keep the line start, drop the opener, capitalize the next word when the pattern captured it.
        "opener" => |m, _, _| {
            let word = group(m, 2); // ASCII letters only
            let mut out = group(m, 1).to_string();
            if let Some(first) = word.chars().next() {
                out.push(first.to_ascii_uppercase());
                out.push_str(&word[1..]);
            }
            out
        },
        // Inside a double-quoted string a plain quote would end it, so it is escaped.
        "quote_double" => |m, text, _| {
            let at = m.get(0).unwrap().start();
            let (a, _) = line_bounds(text, at);
            let mut n = 0;
            let mut prev = None;
            for c in text[a..at].chars() {
                if c == '"' && prev != Some('\\') {
                    n += 1;
                }
                prev = Some(c);
            }
            if n % 2 == 1 {
                "\\\"".to_string()
            } else {
                "\"".to_string()
            }
        },
        "status_tag" => |m, _, ctx| {
            let c = group(m, 1).chars().next().unwrap_or('\0');
            let tag = SPEC.status_of.get(&c).cloned().unwrap_or_default();
            if let (Some(at), Some(levelno)) = (SPEC.spec.status_redundant_at.get(&tag), ctx.levelno) {
                if level_number(at).is_some_and(|l| levelno >= l) {
                    return String::new();
                }
            }
            tag + " "
        },
        "dash_run" => dash_run,
        _ => return None,
    };
    Some(f)
}

fn dash_run(m: &Captures, s: &str, ctx: &Ctx) -> String {
    let whole = m.get(0).unwrap();
    let (start, end) = (whole.start(), whole.end());
    let (lead, run, trail) = (group(m, 1), group(m, 2), group(m, 3));
    let spec = &SPEC.spec;
    if run.starts_with('ᅳ') && start + lead.len() > 0 {
        if let Some(before) = s[..start + lead.len()].chars().next_back() {
            if SPEC.choseong.is_match(before.encode_utf8(&mut [0; 4])).unwrap_or(false) {
                return whole.as_str().to_string(); // part of a composed old-style syllable
            }
        }
    }
    let prev = s[..start].chars().next_back().unwrap_or('\n');
    let next = s[end..].chars().next().unwrap_or('\n');
    let inner = wordish(prev, &spec.dash_word_before) && wordish(next, &spec.dash_word_after);
    // When the dash goes, keep one space if there was one and text follows on both sides.
    let gap = if (!lead.is_empty() || !trail.is_empty())
        && !is_space(prev)
        && !is_space(next)
        && !spec.dash_word_after.contains(prev)
        && !spec.dash_tight_before.contains(next)
    {
        " "
    } else {
        ""
    };
    if run.chars().count() >= 2 {
        return if inner { " " } else { gap }.to_string(); // separator or emoticon: ㅡㅡ, ──
    }
    let range_after = SPEC.id_after.is_match(&s[end..]).unwrap_or(false);
    if is_digit(prev) && (is_digit(next) || range_after) {
        return if ctx.profile == "reader" { "~" } else { "-" }.to_string(); // 1–2, H1–H5
    }
    let line_start = s[..start].rfind('\n').map_or(0, |i| i + 1);
    let head = &s[line_start..start];
    if py_strip(head).is_empty() && !trail.is_empty() {
        return format!("{lead}- "); // list marker at line start
    }
    if inner {
        return if ctx.profile == "reader" {
            ctx.dash_inline.clone()
        } else {
            " - ".to_string()
        };
    }
    // An empty cell after column padding, a table bar or a format placeholder: keep it, in ASCII.
    let cell = lead.chars().count() >= 2 || lead.contains('\t') || prev == '|' || prev == '}';
    if !lead.is_empty() && cell && !py_strip(head).is_empty() && (next == '\n' || next == '|' || trail.contains('\t')) {
        return format!("{lead}-{trail}");
    }
    gap.to_string()
}

/// Python's `Match.expand` for the replacement strings in the spec (`\1`, `\g<1>`, `\g<name>`).
fn expand(template: &str, m: &Captures) -> String {
    let t: Vec<char> = template.chars().collect();
    let mut out = String::new();
    let mut i = 0;
    while i < t.len() {
        let c = t[i];
        if c != '\\' || i + 1 >= t.len() {
            out.push(c);
            i += 1;
            continue;
        }
        let n = t[i + 1];
        if n.is_ascii_digit() {
            let mut j = i + 1;
            while j < t.len() && t[j].is_ascii_digit() {
                j += 1;
            }
            let idx: usize = t[i + 1..j].iter().collect::<String>().parse().unwrap_or(0);
            out.push_str(group(m, idx));
            i = j;
        } else if n == 'g' && t.get(i + 2) == Some(&'<') {
            let close = t[i + 3..].iter().position(|&c| c == '>').unwrap_or(0);
            let name: String = t[i + 3..i + 3 + close].iter().collect();
            out.push_str(match name.parse::<usize>() {
                Ok(idx) => group(m, idx),
                Err(_) => m.name(&name).map_or("", |g| g.as_str()),
            });
            i += 4 + close;
        } else {
            out.push(match n {
                'n' => '\n',
                't' => '\t',
                '\\' => '\\',
                _ => {
                    out.push(c);
                    i += 1;
                    continue;
                }
            });
            i += 2;
        }
    }
    out
}

/// Python's `re.sub` with a function: every non-overlapping match, left to right.
fn sub(re: &Regex, text: &str, mut f: impl FnMut(&Captures) -> String) -> String {
    let mut out = String::with_capacity(text.len());
    let mut last = 0;
    for caps in re.captures_iter(text) {
        let caps = caps.expect("slopdam: regex failed");
        let whole = caps.get(0).unwrap();
        out.push_str(&text[last..whole.start()]);
        out.push_str(&f(&caps));
        last = whole.end();
    }
    out.push_str(&text[last..]);
    out
}

/// Options select how text is cleaned. The default is reader, basic, colon.
#[derive(Clone, Debug)]
pub struct Options {
    /// "reader" (default): plain text for people, or "dev": grep-friendly text for tools.
    pub profile: String,
    /// "basic" (default), "strong" or "strict".
    pub level: String,
    /// Rule IDs or groups to turn off, such as "emoji" or "dash.run".
    pub disable: Vec<String>,
    /// What an inline dash becomes in reader: "colon" (default), "comma", "hyphen" or "space".
    pub dash_inline: String,
}

impl Default for Options {
    fn default() -> Self {
        Options {
            profile: "reader".into(),
            level: "basic".into(),
            disable: Vec::new(),
            dash_inline: "colon".into(),
        }
    }
}

/// One trace `clean` would change. `start` and `end` are byte offsets into the input.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Finding {
    pub rule_id: String,
    pub description: String,
    pub start: usize,
    pub end: usize,
    pub text: String,
    /// The replacement, or `None` when the rule only reports.
    pub fix: Option<String>,
}

struct Rule {
    id: String,
    description: String,
    index: usize,
    action: Option<Action>,
}

/// Cleans text with one profile and level. It is cheap to share between threads.
pub struct Sanitizer {
    profile: String,
    dash_inline: String,
    rules: Vec<Rule>,
}

impl Default for Sanitizer {
    fn default() -> Self {
        Sanitizer::new(&Options::default()).unwrap()
    }
}

impl Sanitizer {
    /// A sanitizer for the options, or an error for an unknown profile, level or dash style.
    pub fn new(o: &Options) -> Result<Sanitizer, String> {
        let spec = &SPEC.spec;
        // An empty option means its default, as in the other ports.
        let o = Options {
            profile: if o.profile.is_empty() {
                "reader".into()
            } else {
                o.profile.clone()
            },
            level: if o.level.is_empty() {
                "basic".into()
            } else {
                o.level.clone()
            },
            disable: o.disable.clone(),
            dash_inline: if o.dash_inline.is_empty() {
                spec.default_dash_inline.clone()
            } else {
                o.dash_inline.clone()
            },
        };
        if !spec.profiles.contains(&o.profile) {
            return Err(format!(
                "slopdam: unknown profile {:?}, expected one of {:?}",
                o.profile, spec.profiles
            ));
        }
        let Some(wanted) = spec.levels.iter().position(|l| *l == o.level) else {
            return Err(format!(
                "slopdam: unknown level {:?}, expected one of {:?}",
                o.level, spec.levels
            ));
        };
        let dash_inline = spec
            .dash_inline
            .get(&o.dash_inline)
            .ok_or_else(|| format!("slopdam: unknown dash inline style {:?}", o.dash_inline))?
            .clone();
        let mut rules = Vec::new();
        for (index, r) in spec.rules.iter().enumerate() {
            let level = spec.levels.iter().position(|l| *l == r.level).unwrap_or(usize::MAX);
            let off = o
                .disable
                .iter()
                .any(|d| r.id == *d || r.id.starts_with(&format!("{d}.")));
            let Some(a) = r.actions.get(&o.profile) else { continue };
            if level > wanted || off {
                continue;
            }
            let action = match a.kind.as_str() {
                "replace" => Some(Action::Replace(a.value.clone())),
                "function" => {
                    Some(Action::Function(function(&a.name).ok_or_else(|| {
                        format!("slopdam: spec function {} is not implemented", a.name)
                    })?))
                }
                _ => None,
            };
            rules.push(Rule {
                id: r.id.clone(),
                description: r.description.clone(),
                index,
                action,
            });
        }
        Ok(Sanitizer {
            profile: o.profile.clone(),
            dash_inline,
            rules,
        })
    }

    fn apply(&self, text: &str, ctx: &Ctx) -> String {
        let mut text = text.to_string();
        for r in &self.rules {
            let Some(action) = &r.action else { continue };
            let re = &SPEC.rules[r.index];
            text = match action {
                Action::Replace(value) => sub(re, &text, |m| expand(value, m)),
                Action::Function(f) => {
                    let current = text.clone();
                    sub(re, &current, |m| f(m, &current, ctx))
                }
            };
        }
        text
    }

    /// Remove AI traces from text.
    pub fn clean(&self, text: &str) -> String {
        self.clean_level(text, None)
    }

    /// `clean` for a log record at the given level (`LEVEL_ERROR`, `LEVEL_WARNING`, ...), so that
    /// dev drops a `[FAIL]` or `[WARN]` tag the level already says.
    pub fn clean_level(&self, text: &str, levelno: Option<i32>) -> String {
        let ctx = Ctx {
            profile: self.profile.clone(),
            dash_inline: self.dash_inline.clone(),
            levelno,
        };
        let mut cur = splitlines(text).join("\n");
        for _ in 0..SPEC.spec.tidy.max_passes {
            let next = self.clean_once(&cur, &ctx);
            if next == cur {
                break;
            }
            cur = next;
        }
        cur
    }

    fn clean_once(&self, text: &str, ctx: &Ctx) -> String {
        let mut saved: Vec<String> = Vec::new();
        let masked = sub(&SPEC.protect, text, |m| {
            let mut kept = m.get(0).unwrap().as_str().to_string();
            // reader drops the backticks, but only when the code itself is clean.
            if let Some(code) = m.name("code") {
                if self.profile == "reader" && self.apply(code.as_str(), ctx) == code.as_str() {
                    kept = code.as_str().to_string();
                }
            }
            saved.push(kept);
            char::from_u32(PUA + saved.len() as u32 - 1).unwrap().to_string()
        });
        let out = self.apply(&masked, ctx);
        // No rule adds or removes a line break, so lines compare one to one. Only lines a rule
        // changed are tidied, while protected spans are still masked.
        let before: Vec<&str> = masked.split('\n').collect();
        let tidied: Vec<String> = out
            .split('\n')
            .enumerate()
            .map(|(i, line)| {
                if before.get(i) == Some(&line) {
                    return line.to_string();
                }
                let line = sub(&SPEC.multi_space, line, |_| " ".to_string());
                sub(&SPEC.quote_space, &line, |_| String::new())
            })
            .collect();
        let restored: String = tidied
            .join("\n")
            .chars()
            .map(|c| match (c as u32).checked_sub(PUA).map(|i| i as usize) {
                Some(i) if is_pua(c) && i < saved.len() => saved[i].clone(),
                _ => c.to_string(),
            })
            .collect();
        let mut lines: Vec<&str> = Vec::new();
        for line in splitlines(&restored) {
            let line = if lines.is_empty() {
                py_strip(line)
            } else {
                py_rstrip(line)
            };
            if !line.is_empty() {
                lines.push(line);
            }
        }
        lines.join("\n")
    }

    /// What `clean` would change, in one pass and without tidying, with byte offsets into text.
    pub fn findings(&self, text: &str) -> Vec<Finding> {
        let ctx = Ctx {
            profile: self.profile.clone(),
            dash_inline: self.dash_inline.clone(),
            levelno: None,
        };
        let orig: Vec<char> = text.chars().collect();
        // The working text as characters and, per character, its span in orig (characters).
        let mut work: Vec<char> = Vec::new();
        let mut spans: Vec<(usize, usize)> = Vec::new();
        let byte_to_char = |s: &str| {
            let mut map = vec![0; s.len() + 1];
            let mut n = 0;
            for (b, c) in s.char_indices() {
                map[b] = n;
                n += 1;
                for k in 1..c.len_utf8() {
                    map[b + k] = n;
                }
            }
            map[s.len()] = n;
            map
        };
        let at = byte_to_char(text);
        let mut last = 0;
        for m in SPEC.protect.find_iter(text) {
            let m = m.expect("slopdam: regex failed");
            let (a, b) = (at[m.start()], at[m.end()]);
            for (i, &c) in orig.iter().enumerate().take(a).skip(last) {
                work.push(c);
                spans.push((i, i + 1));
            }
            work.push(char::from_u32(PUA).unwrap()); // protected spans are opaque to every rule
            spans.push((a, b));
            last = b;
        }
        for (i, &c) in orig.iter().enumerate().skip(last) {
            work.push(c);
            spans.push((i, i + 1));
        }

        let mut found: Vec<(usize, usize, usize, Option<String>)> = Vec::new(); // rule, start, end, fix
        for (ri, r) in self.rules.iter().enumerate() {
            let work_str: String = work.iter().collect();
            let wat = byte_to_char(&work_str);
            let mut pieces: Vec<char> = Vec::new();
            let mut new_spans: Vec<(usize, usize)> = Vec::new();
            let mut pos = 0;
            let mut changed = false;
            for caps in SPEC.rules[r.index].captures_iter(&work_str) {
                let caps = caps.expect("slopdam: regex failed");
                let whole = caps.get(0).unwrap();
                let (ms, me) = (wat[whole.start()], wat[whole.end()]);
                let fix = r.action.as_ref().map(|a| match a {
                    Action::Replace(v) => expand(v, &caps),
                    Action::Function(f) => f(&caps, &work_str, &ctx),
                });
                let matched = whole.as_str();
                let (mut start, mut end) = (0, 0);
                if me > ms {
                    start = spans[ms].0;
                    end = spans[me - 1].1;
                    if !py_strip(matched).is_empty() && fix.as_deref() != Some(matched) {
                        found.push((ri, start, end, fix.clone()));
                    }
                }
                if let Some(fix) = fix.filter(|f| f != matched) {
                    changed = true;
                    pieces.extend_from_slice(&work[pos..ms]);
                    new_spans.extend_from_slice(&spans[pos..ms]);
                    for c in fix.chars() {
                        pieces.push(c);
                        new_spans.push((start, end));
                    }
                    pos = me;
                }
            }
            if changed {
                pieces.extend_from_slice(&work[pos..]);
                new_spans.extend_from_slice(&spans[pos..]);
                work = pieces;
                spans = new_spans;
            }
        }

        // by (start, -end), then drop hits nested inside an earlier one
        found.sort_by(|a, b| a.1.cmp(&b.1).then(b.2.cmp(&a.2)));
        let mut byte_at = vec![0; orig.len() + 1];
        for (i, c) in orig.iter().enumerate() {
            byte_at[i + 1] = byte_at[i] + c.len_utf8();
        }
        let mut kept: Vec<(usize, usize)> = Vec::new();
        let mut out = Vec::new();
        for (ri, start, end, fix) in found {
            if kept.iter().any(|&(a, b)| a <= start && end <= b) {
                continue;
            }
            kept.push((start, end));
            let r = &self.rules[ri];
            let span: String = orig[start..end].iter().collect();
            out.push(Finding {
                rule_id: r.id.clone(),
                description: r.description.clone(),
                start: byte_at[start],
                end: byte_at[end],
                text: py_strip(&span).to_string(),
                fix,
            });
        }
        out
    }
}

static DEFAULT: LazyLock<Sanitizer> = LazyLock::new(Sanitizer::default);

/// Remove AI traces with the default options (reader, basic).
pub fn clean(text: &str) -> String {
    DEFAULT.clean(text)
}
