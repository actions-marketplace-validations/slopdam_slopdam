// SPDX-License-Identifier: Apache-2.0
// Start an installed VS Code with a throwaway profile and run test/integration/run.cjs in it.
//   node test/integration/launch.mjs "/Applications/Visual Studio Code.app/Contents/MacOS/Electron"
import { execFileSync } from "node:child_process";
import { mkdtempSync, readFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, resolve } from "node:path";

const code = process.argv[2];
const dir = mkdtempSync(join(tmpdir(), "slopdam-vscode-"));
const out = join(dir, "results.txt");
let failed = false;
try {
  execFileSync(code, [
    "--extensionDevelopmentPath=" + resolve("."),
    "--extensionTestsPath=" + resolve("test/integration/run.cjs"),
    "--user-data-dir=" + join(dir, "user"),
    "--extensions-dir=" + join(dir, "extensions"),
    "--disable-workspace-trust", "--skip-welcome", "--skip-release-notes", "--disable-gpu", "--new-window",
  ], { stdio: "inherit", env: { ...process.env, SLOPDAM_TEST_OUT: out, ELECTRON_RUN_AS_NODE: undefined } });
} catch {
  failed = true;
}
console.log(readFileSync(out, "utf8").trim());
process.exit(failed ? 1 : 0);
