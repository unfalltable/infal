#!/usr/bin/env node
/**
 * Zero-dependency MCP launcher (`npx -y infal-mcp`).
 * Resolves and caches the official SHA-256-verified Infal single binary for the
 * current platform (Windows x86_64, macOS arm64, Linux x86_64, Linux ARM64) and
 * starts Infal's built-in 27-tool stdio MCP server (`infal mcp`).
 *
 * Set `INFAL_BIN=/path/to/infal` to use a local pre-downloaded binary offline.
 * Set `INFAL_VERSION=v0.60.0` to pin a specific GitHub Release tag.
 */

import { spawn } from "node:child_process";
import crypto from "node:crypto";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";

const REPO = "unfalltable/infal";
const PKG_VERSION = "v0.60.0";

function detectTarget() {
  const p = process.platform;
  const a = process.arch;
  if (p === "win32" && a === "x64") return { label: "windows-x86_64", ext: ".exe" };
  if (p === "darwin" && a === "arm64") return { label: "macos-arm64", ext: "" };
  if (p === "linux" && a === "x64") return { label: "linux-x86_64", ext: "" };
  if (p === "linux" && a === "arm64") return { label: "linux-arm64", ext: "" };
  throw new Error(
    `Unsupported platform ${p}/${a}. Download manually from https://github.com/${REPO}/releases or set INFAL_BIN.`
  );
}

function findChecksumLine(sumsText, assetName) {
  return sumsText
    .split(/\r?\n/)
    .find((line) => line.trim().endsWith(` ${assetName}`) || line.trim().endsWith(`*${assetName}`));
}

async function fetchChecksumsForTag(tag) {
  const baseUrl = `https://github.com/${REPO}/releases/download/${tag}`;
  const resp = await fetch(`${baseUrl}/SHA256SUMS.txt`, { redirect: "follow" }).catch(() => null);
  if (!resp || !resp.ok) {
    return null;
  }
  return { tag, baseUrl, sumsText: await resp.text() };
}

async function resolveReleaseForAsset(label, ext) {
  if (process.env.INFAL_VERSION && process.env.INFAL_VERSION.trim()) {
    const pinnedTag = process.env.INFAL_VERSION.trim();
    const assetName = `infal-${pinnedTag}-${label}${ext}`;
    const info = await fetchChecksumsForTag(pinnedTag);
    if (!info) {
      throw new Error(`Failed downloading SHA256SUMS.txt for pinned INFAL_VERSION=${pinnedTag}`);
    }
    return { ...info, assetName };
  }

  // Prefer PKG_VERSION if it is published AND includes a binary for this platform;
  // otherwise transparently fall back to releases/latest (so partial pre-releases never break other platforms).
  const pkgAsset = `infal-${PKG_VERSION}-${label}${ext}`;
  const pkgInfo = await fetchChecksumsForTag(PKG_VERSION);
  if (pkgInfo && findChecksumLine(pkgInfo.sumsText, pkgAsset)) {
    return { ...pkgInfo, assetName: pkgAsset };
  }
  if (pkgInfo) {
    process.stderr.write(
      `[infal-mcp] ${PKG_VERSION} does not yet include ${pkgAsset}; falling back to releases/latest...\n`
    );
  }

  const latest = await fetch(`https://github.com/${REPO}/releases/latest`, {
    method: "HEAD",
    redirect: "follow",
  });
  if (!latest.ok) {
    throw new Error(`Unable to resolve latest release tag from GitHub (HTTP ${latest.status})`);
  }
  const latestTag = latest.url.split("/").pop();
  if (!latestTag || !latestTag.startsWith("v")) {
    throw new Error(`Unexpected GitHub releases/latest redirect URL: ${latest.url}`);
  }
  const latestAsset = `infal-${latestTag}-${label}${ext}`;
  const latestInfo = await fetchChecksumsForTag(latestTag);
  if (!latestInfo) {
    throw new Error(`Failed downloading SHA256SUMS.txt for latest release ${latestTag}`);
  }
  return { ...latestInfo, assetName: latestAsset };
}

function cacheDir(tag) {
  const base =
    process.env.XDG_CACHE_HOME ||
    (process.platform === "win32"
      ? process.env.LOCALAPPDATA || path.join(os.homedir(), "AppData", "Local")
      : path.join(os.homedir(), ".cache"));
  return path.join(base, "infal-mcp", tag);
}

async function ensureBinary() {
  if (process.env.INFAL_BIN && fs.existsSync(process.env.INFAL_BIN)) {
    return path.resolve(process.env.INFAL_BIN);
  }
  const { label, ext } = detectTarget();
  const { tag, baseUrl, sumsText, assetName } = await resolveReleaseForAsset(label, ext);
  const dir = cacheDir(tag);
  const binPath = path.join(dir, assetName);
  if (fs.existsSync(binPath)) {
    return binPath;
  }

  fs.mkdirSync(dir, { recursive: true });
  process.stderr.write(`[infal-mcp] Downloading ${assetName} (${tag})...\n`);
  const sumLine = findChecksumLine(sumsText, assetName);
  if (!sumLine) {
    throw new Error(`Checksum entry for ${assetName} not found in SHA256SUMS.txt (${tag})`);
  }
  const expectedSha = sumLine.trim().split(/\s+/)[0].toLowerCase();

  const binResp = await fetch(`${baseUrl}/${assetName}`, { redirect: "follow" });
  if (!binResp.ok) {
    throw new Error(`Failed downloading ${assetName} from ${baseUrl} (HTTP ${binResp.status})`);
  }
  const buf = Buffer.from(await binResp.arrayBuffer());
  const actualSha = crypto.createHash("sha256").update(buf).digest("hex").toLowerCase();
  if (actualSha !== expectedSha) {
    throw new Error(
      `SHA-256 verification failed for ${assetName}: expected ${expectedSha}, got ${actualSha}`
    );
  }

  const tmpPath = `${binPath}.tmp.${process.pid}`;
  fs.writeFileSync(tmpPath, buf, { mode: 0o755 });
  fs.renameSync(tmpPath, binPath);
  if (process.platform !== "win32") {
    fs.chmodSync(binPath, 0o755);
  }
  process.stderr.write(`[infal-mcp] Verified SHA-256 OK -> ${binPath}\n`);
  return binPath;
}

async function main() {
  const binPath = await ensureBinary();
  const userArgs = process.argv.slice(2);
  const launchArgs = userArgs.length > 0 ? userArgs : ["mcp"];
  const child = spawn(binPath, launchArgs, { stdio: "inherit" });
  child.on("error", (err) => {
    process.stderr.write(`[infal-mcp] Failed launching ${binPath}: ${err.message}\n`);
    process.exit(1);
  });
  child.on("exit", (code, signal) => {
    if (signal) process.kill(process.pid, signal);
    process.exit(code ?? 0);
  });
}

main().catch((err) => {
  process.stderr.write(`[infal-mcp] Error: ${err.message}\n`);
  process.exit(1);
});
