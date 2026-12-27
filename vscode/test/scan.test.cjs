// SPDX-License-Identifier: Apache-2.0
"use strict";

const test = require("node:test");
const assert = require("node:assert/strict");
const { Sanitizer } = require("@slopdam/core");
const { scanLine, scanText, fixLine } = require("../src/scan");

const reader = new Sanitizer({ profile: "reader" });
const rules = (line, opts) => scanLine(line, reader, opts).map((f) => [f.ruleId, f.start, f.end, f.fix]);

test("log calls only, by default", () => {
  assert.deepEqual(rules('logger.info("✅ Saved — done")'), [["emoji.pictograph", 13, 15, ""], ["dash.run", 20, 23, ": "]]);
  assert.deepEqual(rules('const title = "— not a log";'), []);
  assert.deepEqual(rules('const title = "— not a log";', { scope: "strings" }), [["dash.run", 15, 17, "- "]]);
  assert.deepEqual(rules('// console.log("✅ commented out")'), []);
  assert.deepEqual(rules('login("✅ user")'), []);
  assert.deepEqual(rules("const link = 'console.anthropic.com → keys';"), []);
});

test("template literals in JavaScript, TypeScript and Go", () => {
  const line = "console.log(`💀 ${unit} 전사!`);";
  assert.deepEqual(rules(line, { languageId: "typescript" }).map((r) => r[0]), ["emoji.pictograph", "tone.exclaim"]);
  assert.deepEqual(rules(line, { languageId: "markdown" }), []); // elsewhere a backtick is inline code
});

test("each string on its own: rules for the start of a message apply", () => {
  assert.equal(fixLine('logger.info("• Saved — done")', reader), 'logger.info("- Saved: done")');
  assert.equal(fixLine('print("## Results", "✅ ok")', reader), 'print("Results", "ok")');
  assert.equal(fixLine('log.info("x — y") if a — b else c', reader), 'log.info("x: y") if a — b else c'); // code is not text
  assert.equal(fixLine('print(("✓ " if ok else "✗ ") + name)', reader), 'print(("✓ " if ok else "✗ ") + name)');
});

test("slopdam: ignore comments", () => {
  assert.deepEqual(rules('log.info("✅ ok — fine")  # slopdam: ignore'), []);
  assert.deepEqual(rules('log.info("✅ ok — fine")  # slopdam: ignore[emoji]').map((r) => r[0]), ["dash.run"]);
});

test("positions are UTF-16 units of the line, as VS Code counts them", () => {
  const line = 'print("🚀🚀 a — b")';
  const [dash] = scanLine(line, reader).filter((f) => f.ruleId === "dash.run");
  assert.equal(line.slice(dash.start, dash.end).trim(), "—");
});

test("fixLine applies every fix and is stable", () => {
  const line = 'logger.info("✅ **Saved** 3 rows — done! 🎉")';
  const fixed = fixLine(line, reader);
  assert.equal(fixed, 'logger.info("Saved 3 rows: done!")');
  assert.equal(fixLine(fixed, reader), fixed);
  assert.deepEqual(scanLine(fixed, reader), []);
});

test("fixLine keeps the code's own spacing", () => {
  assert.equal(fixLine('x = log.info("a — b")  # aligned', reader), 'x = log.info("a: b")  # aligned');
  assert.equal(fixLine('log.info("  indented — kept  ")', reader), 'log.info("  indented: kept  ")');
  assert.equal(fixLine('print("ok 🎉", n)', reader), 'print("ok", n)');
  assert.equal(fixLine("console.log(`done ✅`);", reader, { languageId: "javascript" }), "console.log(`done`);");
  assert.equal(fixLine('log.info("✅ a — b 🎉", "🚀 c — d ✨")', reader), 'log.info("a: b", "c: d")');
});

test("scanText reports line numbers", () => {
  const found = scanText('x = 1\nprint("a — b")\n', reader);
  assert.deepEqual(found.map((f) => [f.line, f.ruleId]), [[1, "dash.run"]]);
});
