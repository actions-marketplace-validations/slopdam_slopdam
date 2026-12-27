// SPDX-License-Identifier: Apache-2.0
// Which strings to check and what slopdam finds in them, without VS Code, so it can be tested on
// its own. Like `slopdam check` on Python files, each string literal is checked on its own, so the
// rules that look at the start of a message (bullets, headings, status emoji, openers) work, and
// code outside the strings is never touched. scope "logCalls" (the default) takes the strings on
// lines that look like a log or print call; "strings" takes every string. Comment lines and
// `slopdam: ignore` comments are skipped as in the CLI.
"use strict";

// Lines that look like a log/print call. Not login(, logout(, logo, or "console.example.com" in a string.
const LOG_CALL = new RegExp(
  "(?:\\blog(?!in|out|os?\\b)\\w*|\\bconsole\\s*\\.\\s*(?:log|info|warn|error|debug|trace)\\b|\\bprint\\w*" +
    "|\\bfmt\\.(?:Print|Sprint|Fprint)\\w*|\\bslog)\\s*[.(]",
  "i",
);
const COMMENT_PREFIXES = ["#", "//", "/*", "*", "--"];
const IGNORE = /slopdam:\s*ignore(?:\[([\w.,\s-]+)\])?/;
// One-line string literals. A backtick string (template literal, Go raw string) counts only in the
// languages that have it; elsewhere a backtick is not a quote.
const STRING = /"(?:[^"\\\n]|\\.)*"|'(?:[^'\\\n]|\\.)*'/g;
const STRING_BACKTICK = /"(?:[^"\\\n]|\\.)*"|'(?:[^'\\\n]|\\.)*'|`(?:[^`\\\n]|\\.)*`/g;
const BACKTICK_STRINGS = new Set(["javascript", "javascriptreact", "typescript", "typescriptreact", "go"]);

const ignored = (ruleId, ids) => ids.some((i) => ruleId === i || ruleId.startsWith(i + "."));

/** The string literals of a line to check: [{start, end}] of their contents, in UTF-16 units. */
function strings(line, { languageId = "", scope = "logCalls" } = {}) {
  if (COMMENT_PREFIXES.some((p) => line.trimStart().startsWith(p))) return [];
  if (scope !== "strings" && !LOG_CALL.test(line)) return [];
  const ignore = IGNORE.exec(line);
  if (ignore && !ignore[1]) return [];
  const out = [];
  for (const m of line.matchAll(BACKTICK_STRINGS.has(languageId) ? STRING_BACKTICK : STRING)) {
    if (m[0].length > 2) out.push({ start: m.index + 1, end: m.index + m[0].length - 1 });
  }
  return out;
}

/**
 * Findings in one line: [{ruleId, description, start, end, text, fix}], start and end in UTF-16
 * units of the line, as VS Code counts them.
 */
function scanLine(line, sanitizer, options = {}) {
  const ignore = IGNORE.exec(line);
  const ids = ignore && ignore[1] ? ignore[1].split(",").map((s) => s.trim()) : [];
  const out = [];
  for (const s of strings(line, options)) {
    for (const f of sanitizer.findings(line.slice(s.start, s.end))) {
      if (!ignored(f.ruleId, ids)) out.push({ ...f, start: f.start + s.start, end: f.end + s.start });
    }
  }
  return out;
}

/** Findings in a document's text: [{line, ...finding}]. */
function scanText(text, sanitizer, options) {
  const out = [];
  text.split(/\r?\n/).forEach((line, n) => {
    for (const f of scanLine(line, sanitizer, options)) out.push({ line: n, ...f });
  });
  return out;
}

/**
 * What `slopdam fix` makes of a literal's text: cleaned by the engine, with the whitespace at
 * either end kept, and left alone when nothing but a symbol would remain ("✓ " if ok else "✗ ").
 */
function fixString(text, sanitizer) {
  const out = sanitizer.clean(text);
  if (!out.trim()) return text;
  return text.slice(0, text.length - text.trimStart().length) + out + text.slice(text.trimEnd().length);
}

/** The line with every checked string literal fixed. A line with a `slopdam: ignore` comment is left alone. */
function fixLine(line, sanitizer, options = {}) {
  if (IGNORE.test(line)) return line;
  let out = line;
  for (const s of strings(line, options).reverse()) {
    const text = line.slice(s.start, s.end);
    if (sanitizer.findings(text).some((f) => f.fix !== null)) out = out.slice(0, s.start) + fixString(text, sanitizer) + out.slice(s.end);
  }
  return out;
}

module.exports = { LOG_CALL, strings, scanLine, scanText, fixString, fixLine };
