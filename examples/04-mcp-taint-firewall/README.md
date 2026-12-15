# Demo 04: Native MCP Client Bridge + `TAINT_UNTRUSTED` Firewall

Infal connects to external ecosystems via standard **Model Context Protocol (MCP)** stdio servers (`--plugin`, `mcp-stdio-v1`) — with real per-call timeouts, `#底线` policy budgets, and a mandatory **`TAINT_UNTRUSTED`** return taint floor:

- **`safe_mcp_call.infal`**: Discovers and invokes a real MCP tool (`mcp.demo.infal_describe`) using both object-map and positional arguments, and prints its structured response.
- **`unsafe_mcp_sql.infal`**: Feeds raw untrusted MCP output straight into a SQL `db.exec(...)` string concatenation — **blocked at runtime (`PLUGIN_TAINT_BLOCK`)** before SQLite executes anything!

## Try It Yourself

Copy `mcp_plugin.example.json` to `mcp_plugin.json` (updating `command[0]` to your local `infal` / `infal.exe` path, or any third-party stdio MCP server command such as `npx ...` or `python ...`), then run:

```bash
# 1. Discover live tools exposed by the external MCP server
infal caps discover --plugin mcp_plugin.json --json

# 2. Static check & run safe MCP call
infal check safe_mcp_call.infal --plugin mcp_plugin.json --no-ai --json
infal run safe_mcp_call.infal --plugin mcp_plugin.json --no-ai

# 3. Verify unsanitized MCP -> SQL sink is blocked at runtime by PLUGIN_TAINT_BLOCK (`[UNTRUSTED]`)
infal run unsafe_mcp_sql.infal --plugin mcp_plugin.json --no-ai
```
