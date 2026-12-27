// SPDX-License-Identifier: Apache-2.0
// Runs inside VS Code (--extensionTestsPath): open documents, wait for slopdam's diagnostics, apply a
// quick fix and "Fix all in this file", and check the text. test/integration/launch.mjs starts it.
"use strict";

const assert = require("node:assert/strict");
const vscode = require("vscode");

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
async function diagnostics(uri, min = 1) {
  for (let i = 0; i < 50; i++) {
    const d = vscode.languages.getDiagnostics(uri).filter((x) => x.source === "slopdam");
    if (d.length >= min) return d;
    await sleep(100);
  }
  return vscode.languages.getDiagnostics(uri).filter((x) => x.source === "slopdam");
}

const EXT = { python: "py", typescript: "ts", javascript: "js", go: "go", markdown: "md" };
let files = 0;

// A real file in a temporary folder: VS Code treats untitled documents differently.
async function open(language, content) {
  const fs = require("node:fs"), path = require("node:path"), os = require("node:os");
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "slopdam-doc-"));
  const file = path.join(dir, `t${files++}.${EXT[language]}`);
  fs.writeFileSync(file, content);
  const doc = await vscode.workspace.openTextDocument(file);
  assert.equal(doc.languageId, language);
  await vscode.window.showTextDocument(doc);
  return doc;
}

async function run() {
  const results = [];
  const check = async (name, fn) => {
    try { await fn(); results.push(`ok ${name}`); } catch (e) { results.push(`FAIL ${name}: ${e.message}`); }
  };

  await check("python diagnostics", async () => {
    const doc = await open("python", 'import logging\nlogging.info("✅ Saved 3 rows — done")\ntitle = "— not a log"\n');
    const d = await diagnostics(doc.uri, 2);
    assert.deepEqual(d.map((x) => [x.range.start.line, x.code]).sort(), [[1, "dash.run"], [1, "emoji.pictograph"]]);
  });

  await check("quick fix", async () => {
    const doc = await open("typescript", "console.log(`💀 ${unit} 전사!`);\n");
    const [d] = (await diagnostics(doc.uri, 2)).filter((x) => x.code === "emoji.pictograph");
    const api = vscode.extensions.getExtension("slopdam.slopdam").exports;
    const actions = api.codeActions(doc, d.range);
    assert.deepEqual(actions.map((a) => a.title), ["slopdam: replace '💀' with ''", "slopdam: fix all in this file"]);
    assert.ok(await vscode.workspace.applyEdit(actions[0].edit));
    assert.equal(doc.getText(), "console.log(`${unit} 전사!`);\n");
  });

  await check("fix all in this file", async () => {
    const doc = await open("javascript", 'console.log("• Saved — done 🎉");\nconst keep = "— not a log";\n');
    await diagnostics(doc.uri, 1);
    const changed = await vscode.commands.executeCommand("slopdam.fixFile");
    assert.equal(changed, 1);
    assert.equal(doc.getText(), 'console.log("- Saved: done");\nconst keep = "— not a log";\n');
  });

  await check("settings: dev profile and strings scope", async () => {
    const c = vscode.workspace.getConfiguration("slopdam");
    await c.update("profile", "dev", vscode.ConfigurationTarget.Global);
    await c.update("scope", "strings", vscode.ConfigurationTarget.Global);
    const doc = await open("go", 'msg := "✅ ok — done"\n');
    const d = await diagnostics(doc.uri, 2);
    assert.ok(d.some((x) => x.message.includes("'[OK] '")), d.map((x) => x.message).join(" | "));
    await c.update("profile", undefined, vscode.ConfigurationTarget.Global);
    await c.update("scope", undefined, vscode.ConfigurationTarget.Global);
  });

  await check("ignored language stays quiet", async () => {
    const doc = await open("markdown", 'print("✅ — ok")\n');
    await sleep(800);
    assert.equal((await diagnostics(doc.uri, 0)).length, 0);
  });

  require("node:fs").writeFileSync(process.env.SLOPDAM_TEST_OUT, results.join("\n") + "\n");
  if (results.some((r) => r.startsWith("FAIL"))) throw new Error(results.join("\n"));
}

module.exports = { run };
