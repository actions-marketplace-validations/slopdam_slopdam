// SPDX-License-Identifier: Apache-2.0
// Bundle the extension and @slopdam/core into one CommonJS file, so the .vsix needs no node_modules.
import { build } from "esbuild";

await build({
  entryPoints: ["src/extension.js"],
  bundle: true,
  platform: "node",
  format: "cjs",
  target: "node20",
  external: ["vscode"],
  outfile: "dist/extension.js",
  logLevel: "warning",
});
console.log("built dist/extension.js");
