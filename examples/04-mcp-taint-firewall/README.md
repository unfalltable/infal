# Demo 04: Workspace `infal.mcp.json` + Compile-Time & Runtime `TAINT_UNTRUSTED` Firewall

Infal connects to external ecosystems via standard **Model Context Protocol (MCP)** stdio servers — either via explicit `--plugin` manifests OR zero-flag workspace **`infal.mcp.json`** (supporting standard Claude/Cursor `{ "mcpServers": { ... } }` format) — with real per-call timeouts, `#底线` policy budgets, and a mandatory **`TAINT_UNTRUSTED`** return taint floor:

- **`safe_mcp_call.infal`**: Discovers and invokes a real MCP tool (`mcp.demo.infal_describe`) using both object-map and positional arguments, and prints its structured response.
- **`unsafe_mcp_sql.infal`**: Feeds raw untrusted MCP output straight into a SQL `db.exec(...)` string concatenation — **blocked at compile time (`TAINT_LEAK`)** during `infal check` before any bytecode executes (with runtime `PLUGIN_TAINT_BLOCK` defense-in-depth)!

## Try It Yourself

Create `infal.mcp.json` in this folder (or pass `--plugin mcp_plugin.json`, updating the executable path to your local `infal` / `infal.exe` or any third-party stdio MCP server such as `npx ...` or `python ...`), then run:

```bash
# 1. Discover live tools exposed by the workspace MCP server (no --plugin flag needed!)
infal caps discover --json

# 2. Static check & run safe MCP call
infal check safe_mcp_call.infal --no-ai --json
infal run safe_mcp_call.infal --no-ai

# 3. Verify unsanitized MCP -> SQL sink is blocked at COMPILE TIME by TAINT_LEAK (`[UNTRUSTED]`)
infal check unsafe_mcp_sql.infal --no-ai --json
```
