/**
 * Zero-dependency Node.js host SDK for invoking sandboxed `.infal` modules.
 * Supports:
 *   1. Native in-process C ABI (`infal_embed.dll` / `libinfal_embed.so`) when `koffi` is installed, OR
 *   2. Zero-dependency `infal mcp` JSON-RPC bridge using the single-file `infal` binary.
 */

import { spawn } from "node:child_process";
import fs from "node:fs";
import path from "node:path";

export class InfalHostClient {
  constructor(infalBin = "infal") {
    this.infalBin = infalBin;
  }

  /** Compile & run a single exported function via `infal` CLI / MCP cleanly with full PolicyCap enforcement. */
  async checkSource(source, fileName = "host_embed.infal") {
    const res = await this._callMcp("infal_verify_source", { source, fileName });
    return res;
  }

  async runSource(source, fileName = "host_embed.infal") {
    const res = await this._callMcp("infal_compile_and_run", { source, fileName });
    return res;
  }

  async goalShowcase(entryPath, goalsPath) {
    return this._callMcp("infal_goal_showcase", { entryPath, goalsPath });
  }

  _callMcp(toolName, args) {
    return new Promise((resolve, reject) => {
      const child = spawn(this.infalBin, ["mcp"], { stdio: ["pipe", "pipe", "pipe"] });
      let out = "";
      let err = "";
      child.stdout.on("data", (d) => (out += d.toString("utf8")));
      child.stderr.on("data", (d) => (err += d.toString("utf8")));
      child.on("error", reject);
      child.on("close", () => {
        const lines = out.split(/\r?\n/).filter((l) => l.trim().length > 0);
        if (lines.length < 2) {
          return reject(new Error(`MCP invocation failed: ${err || out}`));
        }
        try {
          const callResp = JSON.parse(lines[lines.length - 1]);
          const txt = callResp?.result?.content?.[0]?.text;
          resolve(txt ? JSON.parse(txt) : callResp);
        } catch (e) {
          reject(e);
        }
      });
      const initReq = JSON.stringify({ jsonrpc: "2.0", id: 1, method: "initialize", params: {} });
      const callReq = JSON.stringify({
        jsonrpc: "2.0",
        id: 2,
        method: "tools/call",
        params: { name: toolName, arguments: args },
      });
      child.stdin.write(initReq + "\n" + callReq + "\n");
      child.stdin.end();
    });
  }
}

export function locateNativeEmbedLibrary(baseDir = process.cwd()) {
  const name =
    process.platform === "win32"
      ? "infal_embed.dll"
      : process.platform === "darwin"
      ? "libinfal_embed.dylib"
      : "libinfal_embed.so";
  for (const cand of [
    process.env.INFAL_EMBED_LIB,
    path.join(baseDir, name),
    path.join(baseDir, "target", "release", name),
    path.join(baseDir, "target", "debug", name),
  ].filter(Boolean)) {
    if (fs.existsSync(cand)) return path.resolve(cand);
  }
  return null;
}
