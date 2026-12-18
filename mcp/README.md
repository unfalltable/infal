# Connecting Infal MCP (27 Built-In Safety Gate Tools)

Infal ships with a zero-dependency, single-binary **27-tool MCP server** (`infal mcp`) compatible with **Claude Code**, **OpenAI Codex CLI**, **Cursor**, **Windsurf**, and any stdio/Streamable-HTTP MCP client.

## Quick Setup (Claude Code / Cursor / Codex)

Download the single-file `infal` binary for your platform from [GitHub Releases](https://github.com/unfalltable/infal/releases), then register it:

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

Infal enforces a hard boundary between **AI drafting** and **human production promotion**:

| Role | Allowed MCP Tools | Forbidden / Blocked by Engine |
|---|---|---|
| **AI Coding Agent** (`infal mcp`) | `infal_verify_source`, `infal_run_specs`, `infal_mutation_test`, `infal_clarify_scan`, `infal_clarify_propose` (draft only), `infal_verify_patch`, `infal_goal_status`, `infal_shadow_diff` (read-only), `infal_vault_status` (read-only) | **Cannot** downgrade `L2` risk (`RISK_DOWNGRADE_REJECTED`), **cannot** self-confirm `L2` sign-offs (`PERMISSION_DENIED`), and **cannot** promote signed production revisions |
| **Human Owner** (`infal studio` / CLI) | Reviews plain-language `#底线` promises, tries live inputs in VM, signs off `L2` business assumptions (`infal clarify confirm` / 1-click UI), promotes Ed25519-signed vault revisions, or rolls back in milliseconds | Zero raw source reading required |

`server.json` in this directory follows the Official MCP Registry schema (`io.github.unfalltable/infal`) for directory indexing (Glama / PulseMCP / Smithery).
