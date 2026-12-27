// SPDX-License-Identifier: Apache-2.0
//! Translate the Python `re` patterns in the spec into fancy-regex patterns with Python's
//! meaning, and Python's own character tests. Rust's `regex` crate has no lookbehind or back
//! references, which the spec uses, so the engine is `fancy-regex`. The translation mirrors
//! `go/pyregex.go`:
//!
//! - `\w \s \d \b` are Unicode-aware as in Python 3, written out as explicit classes
//! - `\A \Z` are the start and end of the whole string, `\UXXXXXXXX` the character itself
//! - `.` is any character except `\n`; `^ $` are Python's anchors, and with the multiline flag
//!   only `\n` separates lines
//! - inside a class `[`, `&` and `~` are literal (Rust reads `[`, `&&`, `~~` as set syntax), and
//!   outside one a `{` that does not start a repetition is literal

use fancy_regex::Regex;
use std::sync::LazyLock;

const PY_WORD: &str = r"\p{L}\p{N}_";
const PY_SPACE: &str =
    r"\t-\r\x{1c}-\x{20}\x{85}\x{a0}\x{1680}\x{2000}-\x{200a}\x{2028}\x{2029}\x{202f}\x{205f}\x{3000}";

fn word_boundary() -> String {
    format!(r"(?:(?<=[{w}])(?![{w}])|(?<![{w}])(?=[{w}]))", w = PY_WORD)
}

/// Whether `rs[i..]` starts a repetition such as `{2}`, `{2,}` or `{2,5}`.
fn is_repetition(rs: &[char], i: usize) -> bool {
    let mut j = i + 1;
    let digits = |j: &mut usize| {
        let s = *j;
        while *j < rs.len() && rs[*j].is_ascii_digit() {
            *j += 1;
        }
        *j > s
    };
    if !digits(&mut j) {
        return false;
    }
    if j < rs.len() && rs[j] == ',' {
        j += 1;
        digits(&mut j);
    }
    j < rs.len() && rs[j] == '}'
}

pub(crate) fn translate(src: &str, multiline: bool) -> Result<String, String> {
    let rs: Vec<char> = src.chars().collect();
    let mut out = String::new();
    let mut in_class = false;
    let mut class_start = false; // right after `[` or `[^`
    let fail = |what: &str| Err(format!("slopdam: cannot translate {what} in /{src}/"));
    let mut i = 0;
    while i < rs.len() {
        let ch = rs[i];
        let first = class_start;
        class_start = false;
        if ch == '\\' {
            let Some(&n) = rs.get(i + 1) else {
                return fail("a trailing backslash");
            };
            i += 2;
            match n {
                'w' => out.push_str(&if in_class {
                    PY_WORD.to_string()
                } else {
                    format!("[{PY_WORD}]")
                }),
                's' => out.push_str(&if in_class {
                    PY_SPACE.to_string()
                } else {
                    format!("[{PY_SPACE}]")
                }),
                'd' => out.push_str(r"\p{Nd}"),
                'W' | 'S' | 'D' | 'B' | 'A' | 'Z' if in_class => return fail(&format!("\\{n} in a class")),
                'W' => out.push_str(&format!("[^{PY_WORD}]")),
                'S' => out.push_str(&format!("[^{PY_SPACE}]")),
                'D' => out.push_str(r"\P{Nd}"),
                'B' => out.push_str(&format!("(?!{})", word_boundary())),
                'A' => out.push_str(r"(?<![\s\S])"),
                'Z' => out.push_str(r"(?![\s\S])"),
                'b' if in_class => out.push_str(r"\x{8}"),
                'b' => out.push_str(&word_boundary()),
                'U' | 'u' | 'x' => {
                    let len = match n {
                        'U' => 8,
                        'u' => 4,
                        _ => 2,
                    };
                    let hex: String = rs.get(i..i + len).map(|s| s.iter().collect()).unwrap_or_default();
                    if hex.len() != len || u32::from_str_radix(&hex, 16).is_err() {
                        return fail(&format!("\\{n}{hex}"));
                    }
                    out.push_str(&format!("\\x{{{hex}}}"));
                    i += len;
                }
                'n' | 't' | 'r' | 'f' | 'v' => {
                    out.push('\\');
                    out.push(n);
                }
                '0' => out.push_str(r"\x{0}"),
                '1'..='9' => {
                    out.push('\\');
                    out.push(n);
                }
                c if c.is_alphanumeric() => return fail(&format!("\\{c}")),
                c if c.is_ascii_punctuation() => {
                    out.push('\\');
                    out.push(c);
                }
                c => out.push(c),
            }
            continue;
        }
        if in_class {
            match ch {
                ']' if !first => in_class = false,
                ']' => {
                    out.push_str(r"\]");
                    i += 1;
                    continue;
                }
                '[' | '&' | '~' => {
                    out.push('\\');
                    out.push(ch);
                    i += 1;
                    continue;
                }
                _ => {}
            }
            out.push(ch);
            i += 1;
            continue;
        }
        let rest: String = rs[i..rs.len().min(i + 4)].iter().collect();
        match ch {
            '[' => {
                in_class = true;
                out.push('[');
                i += 1;
                if rs.get(i) == Some(&'^') {
                    out.push('^');
                    i += 1;
                }
                class_start = true;
                continue;
            }
            '.' => out.push_str(r"[^\n]"),
            '^' => out.push_str(if multiline { r"(?<![^\n])" } else { r"(?<![\s\S])" }),
            '$' => out.push_str(if multiline { r"(?![^\n])" } else { r"(?=\n?(?![\s\S]))" }),
            '{' if !is_repetition(&rs, i) => out.push_str(r"\{"),
            '}' => {
                // A `}` that closes a repetition was already copied with its `{`; this one is literal.
                out.push_str(r"\}");
            }
            '(' if rest == "(?P<" => {
                out.push_str("(?P<");
                i += 4;
                continue;
            }
            '(' if rest.starts_with("(?P=") || rest.starts_with("(?#") => {
                return fail("a named back reference or comment")
            }
            '{' => {
                // a repetition: copy it whole, so its `}` is not escaped
                while i < rs.len() && rs[i] != '}' {
                    out.push(rs[i]);
                    i += 1;
                }
                out.push('}');
            }
            _ => out.push(ch),
        }
        i += 1;
    }
    Ok(out)
}

pub(crate) fn compile(pattern: &str, flags: &[String]) -> Regex {
    let multiline = flags.iter().any(|f| f == "multiline");
    let src = translate(pattern, multiline).unwrap_or_else(|e| panic!("{e}"));
    Regex::new(&src).unwrap_or_else(|e| panic!("slopdam: bad pattern /{pattern}/ as /{src}/: {e}"))
}

static ALNUM: LazyLock<Regex> = LazyLock::new(|| Regex::new(r"^[\p{L}\p{N}]$").unwrap());
static ND: LazyLock<Regex> = LazyLock::new(|| Regex::new(r"^\p{Nd}$").unwrap());

/// Python's `str.isalnum()` for one character: letters and numbers (L*, N*).
pub(crate) fn is_alnum(c: char) -> bool {
    c.is_ascii_alphanumeric() || (!c.is_ascii() && ALNUM.is_match(c.encode_utf8(&mut [0; 4])).unwrap_or(false))
}

/// Python's `str.isdigit()` for one character: Nd plus superscripts, circled digits and the like.
pub(crate) fn is_digit(c: char) -> bool {
    const EXTRA: &[(u32, u32)] = &[
        (0xB2, 0xB3),
        (0xB9, 0xB9),
        (0x1369, 0x1371),
        (0x19DA, 0x19DA),
        (0x2070, 0x2070),
        (0x2074, 0x2079),
        (0x2080, 0x2089),
        (0x2460, 0x2468),
        (0x2474, 0x247C),
        (0x2488, 0x2490),
        (0x24EA, 0x24EA),
        (0x24F5, 0x24FD),
        (0x24FF, 0x24FF),
        (0x2776, 0x277E),
        (0x2780, 0x2788),
        (0x278A, 0x2792),
        (0x10A40, 0x10A43),
        (0x10E60, 0x10E68),
        (0x11052, 0x1105A),
        (0x1F100, 0x1F10A),
    ];
    if c.is_ascii_digit() {
        return true;
    }
    let n = c as u32;
    EXTRA.iter().any(|&(a, b)| a <= n && n <= b)
        || (!c.is_ascii() && ND.is_match(c.encode_utf8(&mut [0; 4])).unwrap_or(false))
}

/// Python's `str.isspace()` for one character.
pub(crate) fn is_space(c: char) -> bool {
    matches!(c as u32, 0x09..=0x0D | 0x1C..=0x20 | 0x85 | 0xA0 | 0x1680 | 0x2000..=0x200A | 0x2028 | 0x2029 | 0x202F | 0x205F | 0x3000)
}

pub(crate) fn py_strip(s: &str) -> &str {
    s.trim_matches(is_space)
}

pub(crate) fn py_rstrip(s: &str) -> &str {
    s.trim_end_matches(is_space)
}

/// Python's `str.splitlines()`.
pub(crate) fn splitlines(s: &str) -> Vec<&str> {
    let mut lines = Vec::new();
    let mut start = 0;
    let mut it = s.char_indices().peekable();
    while let Some((i, c)) = it.next() {
        match c {
            '\r' => {
                lines.push(&s[start..i]);
                start = i + 1;
                if let Some(&(j, '\n')) = it.peek() {
                    it.next();
                    start = j + 1;
                }
            }
            '\n' | '\x0b' | '\x0c' | '\x1c' | '\x1d' | '\x1e' | '\u{85}' | '\u{2028}' | '\u{2029}' => {
                lines.push(&s[start..i]);
                start = i + c.len_utf8();
            }
            _ => {}
        }
    }
    if start < s.len() {
        lines.push(&s[start..]);
    }
    lines
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn every_spec_pattern_compiles() {
        let spec: serde_json::Value = serde_json::from_str(include_str!("spec.json")).unwrap();
        for r in spec["rules"].as_array().unwrap() {
            let flags: Vec<String> = r["flags"]
                .as_array()
                .unwrap()
                .iter()
                .map(|f| f.as_str().unwrap().to_string())
                .collect();
            compile(r["pattern"].as_str().unwrap(), &flags);
        }
        compile(spec["protected_spans"].as_str().unwrap(), &[]);
        for key in ["multi_space", "quote_space"] {
            compile(spec["tidy"][key].as_str().unwrap(), &[]);
        }
    }

    #[test]
    fn python_character_tests() {
        assert!(is_alnum('가') && is_alnum('٣') && !is_alnum('_') && !is_alnum('—'));
        assert!(is_digit('²') && is_digit('३') && !is_digit('½'));
        assert!(is_space('\u{3000}') && !is_space('\u{200b}'));
        assert_eq!(splitlines("a\r\nb\u{2028}c\n"), vec!["a", "b", "c"]);
    }
}
