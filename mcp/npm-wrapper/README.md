# `infal-mcp` — Infal 27-Tool Production Safety Gate MCP Server

Zero-dependency `npx` launcher for **[Infal](https://github.com/unfalltable/infal)** — a verifiable production runtime and zero-code safety gate for AI-authored business and agent logic.

## 1-Line Setup (Claude Code / Cursor / Codex)

```json
{
  "mcpServers": {
    "infal": {
      "command": "npx",
      "args": ["-y", "infal-mcp"]
    }
  }
}
```

On first run, `infal-mcp` downloads the official precompiled single binary for your platform (`windows-x86_64`, `macos-arm64`, `linux-x86_64`, `linux-arm64`) from GitHub Releases, **verifies its SHA-256 checksum against `SHA256SUMS.txt`**, caches it locally, and starts `infal mcp` over stdio.

- **Offline / Pre-installed Binary**: set `INFAL_BIN=/path/to/infal` to skip downloading.
- **Open-Source Admission TCB**: audit the 943-LOC MIT bytecode verifier directly at [`github.com/unfalltable/infal/tree/main/verifier`](https://github.com/unfalltable/infal/tree/main/verifier).
