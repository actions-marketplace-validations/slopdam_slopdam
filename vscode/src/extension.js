// SPDX-License-Identifier: Apache-2.0
// slopdam for VS Code: AI-style traces in log messages as diagnostics, with quick fixes.
"use strict";

const vscode = require("vscode");
const { Sanitizer } = require("@slopdam/core");
const { scanLine, fixLine } = require("./scan");

const SOURCE = "slopdam";
const FIX_ALL = "slopdam.fixFile";

function settings() {
  const c = vscode.workspace.getConfiguration("slopdam");
  return {
    enable: c.get("enable", true),
    languages: c.get("languages", []),
    scope: c.get("scope", "logCalls"),
    sanitizer: new Sanitizer({ profile: c.get("profile", "reader"), level: c.get("level", "basic"), dashInline: c.get("dashInline", "colon") }),
  };
}

function diagnose(doc, cfg, collection) {
  if (!cfg.enable || !cfg.languages.includes(doc.languageId)) return collection.delete(doc.uri);
  const out = [];
  for (let n = 0; n < doc.lineCount; n++) {
    for (const f of scanLine(doc.lineAt(n).text, cfg.sanitizer, { languageId: doc.languageId, scope: cfg.scope })) {
      const what = f.fix === null ? `${f.description} '${f.text}' (report only)` : `${f.description} '${f.text}' should be '${f.fix}'`;
      const d = new vscode.Diagnostic(new vscode.Range(n, f.start, n, f.end), what,
        f.fix === null ? vscode.DiagnosticSeverity.Information : vscode.DiagnosticSeverity.Warning);
      d.source = SOURCE;
      d.code = f.ruleId;
      out.push(d);
    }
  }
  collection.set(doc.uri, out);
}

/** Replace every line that has a fixable finding with its fixed version. */
function fixAllEdit(doc, cfg) {
  const edit = new vscode.WorkspaceEdit();
  let changed = 0;
  for (let n = 0; n < doc.lineCount; n++) {
    const line = doc.lineAt(n);
    const fixed = fixLine(line.text, cfg.sanitizer, { languageId: doc.languageId, scope: cfg.scope });
    if (fixed !== line.text) {
      edit.replace(doc.uri, line.range, fixed);
      changed++;
    }
  }
  return { edit, changed };
}

class QuickFixes {
  constructor(getSettings) {
    this.settings = getSettings;
  }

  // The lines are scanned again here: diagnostics reach this method as copies, without the fix.
  provideCodeActions(doc, range, context) {
    const cfg = this.settings();
    if (!cfg.enable || !cfg.languages.includes(doc.languageId)) return [];
    const actions = [];
    for (let n = range.start.line; n <= range.end.line; n++) {
      for (const f of scanLine(doc.lineAt(n).text, cfg.sanitizer, { languageId: doc.languageId, scope: cfg.scope })) {
        const where = new vscode.Range(n, f.start, n, f.end);
        if (f.fix === null || !where.intersection(range)) continue;
        const a = new vscode.CodeAction(`slopdam: replace '${f.text}' with '${f.fix}'`, vscode.CodeActionKind.QuickFix);
        a.edit = new vscode.WorkspaceEdit();
        a.edit.replace(doc.uri, where, f.fix);
        a.diagnostics = context.diagnostics.filter((d) => d.source === SOURCE && d.code === f.ruleId && d.range.isEqual(where));
        a.isPreferred = true;
        actions.push(a);
      }
    }
    if (actions.length) {
      const all = new vscode.CodeAction("slopdam: fix all in this file", vscode.CodeActionKind.QuickFix);
      all.command = { command: FIX_ALL, title: all.title };
      actions.push(all);
    }
    return actions;
  }
}

function activate(context) {
  const collection = vscode.languages.createDiagnosticCollection(SOURCE);
  let cfg = settings();
  const timers = new Map();
  const later = (doc) => {
    clearTimeout(timers.get(doc.uri.toString()));
    timers.set(doc.uri.toString(), setTimeout(() => diagnose(doc, cfg, collection), 250));
  };
  const all = () => vscode.workspace.textDocuments.forEach((doc) => diagnose(doc, cfg, collection));

  context.subscriptions.push(
    collection,
    vscode.workspace.onDidOpenTextDocument((doc) => diagnose(doc, cfg, collection)),
    vscode.workspace.onDidChangeTextDocument((e) => later(e.document)),
    vscode.workspace.onDidCloseTextDocument((doc) => collection.delete(doc.uri)),
    vscode.workspace.onDidChangeConfiguration((e) => {
      if (e.affectsConfiguration("slopdam")) { cfg = settings(); all(); }
    }),
    vscode.languages.registerCodeActionsProvider("*", new QuickFixes(() => cfg), { providedCodeActionKinds: [vscode.CodeActionKind.QuickFix] }),
    vscode.commands.registerCommand(FIX_ALL, async () => {
      const editor = vscode.window.activeTextEditor;
      if (!editor) return 0;
      const { edit, changed } = fixAllEdit(editor.document, cfg);
      if (changed) await vscode.workspace.applyEdit(edit);
      return changed;
    }),
    vscode.commands.registerCommand("slopdam.cleanSelection", async () => {
      const editor = vscode.window.activeTextEditor;
      if (!editor) return;
      await editor.edit((b) => {
        for (const sel of editor.selections) if (!sel.isEmpty) b.replace(sel, cfg.sanitizer.clean(editor.document.getText(sel)));
      });
    }),
  );
  all();
  // For the integration tests: VS Code 1.137 does not pass code actions registered by an extension
  // under development back through vscode.executeCodeActionProvider, so they call the provider directly.
  const quickFixes = new QuickFixes(() => cfg);
  return { codeActions: (doc, range) => quickFixes.provideCodeActions(doc, range, { diagnostics: [] }) };
}

function deactivate() {}

module.exports = { activate, deactivate };
