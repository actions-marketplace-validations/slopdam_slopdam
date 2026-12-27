// SPDX-License-Identifier: Apache-2.0
// @slopdam/core/stream: cleaning text as it streams gives the same result as clean() on the whole text.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import { LEVELS, PROFILES, Sanitizer } from "../dist/esm/index.js";
import { cleanStream, cleanTransform, StreamCleaner } from "../dist/esm/stream.js";

const spec = JSON.parse(readFileSync(new URL("../../spec/conformance.json", import.meta.url), "utf8"));
const INPUTS = spec.groups.flatMap((g) => g.cases.map((c) => c.input));
const EDGES = ["", "  ", "\r", "⚠️ warn", "✅ ok", "```py", "---", "**bold**", "  indented — x", " "];

function rng(seed) {
  let s = seed >>> 0;
  return (n) => {
    s = (Math.imul(s, 1664525) + 1013904223) >>> 0;
    return s % n;
  };
}

function pieces(text, r) {
  const cuts = [...new Set(Array.from({ length: r(7) }, () => r(text.length + 1)))].sort((a, b) => a - b);
  const bounds = [0, ...cuts, text.length];
  return bounds.slice(1).map((end, i) => text.slice(bounds[i], end));
}

function streamed(chunks, options) {
  const c = new StreamCleaner(options);
  return chunks.map((x) => c.feed(x)).join("") + c.close();
}

test("every conformance input, split anywhere", () => {
  for (const profile of PROFILES) {
    for (const level of LEVELS) {
      const sanitizer = new Sanitizer({ profile, level });
      const r = rng(profile.length * 7 + level.length);
      for (const text of INPUTS) {
        const want = sanitizer.clean(text);
        assert.equal(streamed([text], { sanitizer }), want, text);
        assert.equal(streamed([...text], { sanitizer }), want, text);
        for (let i = 0; i < 5; i++) assert.equal(streamed(pieces(text, r), { sanitizer }), want, text);
      }
    }
  }
});

test("many lines, split anywhere", () => {
  for (const profile of PROFILES) {
    for (const logLevel of [undefined, "error"]) {
      const sanitizer = new Sanitizer({ profile, level: "strong" });
      const r = rng(profile.length);
      const pool = [...INPUTS, ...EDGES];
      for (let i = 0; i < 1500; i++) {
        const sep = ["\n", "\r\n", "\n\n", " "][r(4)];
        const text = Array.from({ length: 1 + r(5) }, () => pool[r(pool.length)]).join(sep);
        assert.equal(streamed(pieces(text, r), { sanitizer, logLevel }), sanitizer.clean(text, logLevel), text);
      }
    }
  }
});

test("lines come out when they end", () => {
  const c = new StreamCleaner({ profile: "dev" });
  assert.equal(c.feed("✅ Saved — 3 "), "");
  assert.equal(c.feed("rows\n⚠️ disk"), "[OK] Saved - 3 rows");
  assert.equal(c.feed(" low\n   "), "\ndisk low");
  assert.equal(c.feed("\n\n  next **step**"), "");
  assert.equal(c.close(), "\n  next step");
  assert.equal(c.close(), "");
  assert.throws(() => c.feed("more"));
});

test("CRLF split between chunks", () => {
  const c = new StreamCleaner();
  assert.deepEqual([c.feed("a —"), c.feed(" b\r"), c.feed("\nc"), c.close()], ["", "", "a: b", "\nc"]);
});

test("options and errors", () => {
  assert.equal(streamed(["❌ failed\n"], { profile: "dev", logLevel: "error" }), "failed");
  assert.throws(() => new StreamCleaner({ sanitizer: new Sanitizer(), profile: "dev" }), TypeError);
  assert.throws(() => new StreamCleaner().feed(1), TypeError);
});

test("cleanStream over an async iterable", async () => {
  async function* chunks() {
    yield "## Done";
    yield " — ok\n";
    yield "🎉 next";
  }
  const out = [];
  for await (const piece of cleanStream(chunks())) out.push(piece);
  assert.deepEqual(out, ["Done: ok", "\nnext"]);
});

test("cleanTransform as a web stream", async () => {
  const source = new ReadableStream({
    start(controller) {
      for (const piece of ["✅ Saved", " — 3 rows\n", "**next**"]) controller.enqueue(piece);
      controller.close();
    },
  });
  const out = [];
  for await (const piece of source.pipeThrough(cleanTransform({ profile: "dev" }))) out.push(piece);
  assert.deepEqual(out, ["[OK] Saved - 3 rows", "\nnext"]);
});
