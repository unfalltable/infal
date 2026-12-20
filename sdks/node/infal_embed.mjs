/**
 * Zero-dependency Node.js host SDK for invoking verified Infal programs & Production Vaults
 * via the built-in `infal mcp` JSON-RPC bridge (`checkSource`, `runSource`, `shadowDiff`,
 * `vaultStatus`, `auditTcb`). For native in-process C ABI embedding, use `infal_embed.dll` /
 * `libinfal_embed.so` / `libinfal_embed.dylib` (see `sdks/c/` and `sdks/python/`).
 */

import { spawn } from "node:child_process";
import fs from "node:fs";
import path from "node:path";

export class InfalHostClient {
  constructor(infalBin = "infal") {
    this.infalBin = infalBin;
  }

  async checkSource(source, fileName = "host_embed.infal") {
    return this._callMcp("infal_verify_source", { source, fileName });
  }

  async runSource(source, fileName = "host_embed.infal") {
    return this._callMcp("infal_compile_and_run", { source, fileName });
  }

  async goalShowcase(entryPath, goalsPath) {
    return this._callMcp("infal_goal_showcase", { entryPath, goalsPath });
  }

  async shadowDiff(baselinePath, candidatePath, trafficPath) {
    return this._callMcp("infal_shadow_diff", { baselinePath, candidatePath, trafficPath });
  }

  async vaultStatus(vaultDir) {
    return this._callMcp("infal_vault_status", { vaultDir });
  }

  /** Run the 12-invariant Minimal TCB Verifier on an `.ibc.json` file via CLI `--tcb-audit --json`. */
  auditTcb(pbcPath, pubkey = null) {
    return new Promise((resolve, reject) => {
      const args = ["verify", pbcPath, "--tcb-audit", "--json"];
      if (pubkey) args.push("--pubkey", pubkey);
      const child = spawn(this.infalBin, args, { stdio: ["ignore", "pipe", "pipe"] });
      let out = "";
      let err = "";
      child.stdout.on("data", (d) => (out += d.toString("utf8")));
      child.stderr.on("data", (d) => (err += d.toString("utf8")));
      child.on("error", reject);
      child.on("close", () => {
        try {
          resolve(JSON.parse(out.trim()));
        } catch (e) {
          reject(new Error(`auditTcb parse failed: ${err || out}`));
        }
      });
    });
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
