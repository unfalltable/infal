# Connecting & Publishing Infal MCP (27 Built-In Safety Gate Tools)

Infal ships with a zero-dependency, single-binary **27-tool MCP server** (`infal mcp`) compatible with **Claude Code**, **OpenAI Codex CLI**, **Cursor**, **Windsurf**, and any stdio MCP client.

## 1-Line User Setup (`npx` or Direct Binary)

### Option A: Zero-Install `npx` (`infal-mcp` npm launcher, SHA-256 verified)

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

### Option B: Direct Pre-Downloaded Binary (Offline / Air-Gapped)

Download from [GitHub Releases](https://github.com/unfalltable/infal/releases/latest):

```json
{
  "mcpServers": {
    "infal": {
      "command": "/path/to/infal",
      "args": ["mcp"]
    }
  }
}
```

## Authority Separation (Why AI Cannot Approve Its Own Code)

| Role | Allowed Tools | Blocked by Engine |
|---|---|---|
| **AI Coding Agent** (`infal mcp`) | `infal_verify_source`, `infal_run_specs`, `infal_mutation_test`, `infal_clarify_scan`, `infal_clarify_propose` (draft only), `infal_verify_patch`, `infal_goal_status`, `infal_shadow_diff` (read-only), `infal_vault_status` (read-only) | **Cannot** downgrade `L2` risk (`RISK_DOWNGRADE_REJECTED`), **cannot** self-confirm `L2` sign-offs (`PERMISSION_DENIED`), and **cannot** promote signed production revisions |
| **Human Owner** (`infal studio` / CLI) | Reviews plain-language `#底线` promises, tries live inputs in VM, signs off `L2` assumptions, promotes Ed25519-signed vault revisions, or rolls back in milliseconds | Zero raw source reading required |

## Maintainer Publishing Steps (Official MCP Registry + Glama)

1. **Publish the MIT npm launcher** (`mcp/npm-wrapper/`, binds `mcpName: "io.github.unfalltable/infal"`):
   ```bash
   cd mcp/npm-wrapper
   npm login
   npm publish --access public
   ```
2. **Publish to Official MCP Registry** (`registry.modelcontextprotocol.io` -> auto-crawled by Glama / PulseMCP / Smithery):
   ```bash
   mcp-publisher validate mcp/server.json
   mcp-publisher login github
   mcp-publisher publish mcp/server.json
   ```
3. **Claim & Grade on Glama**: submit `https://github.com/unfalltable/infal` at `https://glama.ai/mcp/servers` (uses root `glama.json` + `Dockerfile` to scan and grade all 27 MCP tools automatically).
