# Demo 03: Native MCP Client Bridge + `TAINT_UNTRUSTED` Firewall

Infal connects to external ecosystems via standard **Model Context Protocol (MCP)** stdio servers (`--plugin`, `mcp-stdio-v1`) — while keeping every external tool call inside Infal's `#底线` policy and taint sandbox.

Every response returned from an MCP server enters Infal with a mandatory **`TAINT_UNTRUSTED`** floor:
- **`safe_mcp_call.pons`**: Discovers and invokes a real MCP tool (`mcp.demo.infal_describe`) using both object-map and positional arguments, and prints its structured response.
- **`unsafe_mcp_sql.pons`**: Feeds raw untrusted MCP output straight into a SQL `db.exec(...)` string concatenation — **blocked immediately** by Infal's taint firewall!

## Try It Yourself

Copy `mcp_plugin.example.json` to `mcp_plugin.json` (updating `command[0]` to your local `infal` / `infal.exe` path, or any third-party stdio MCP server command such as `npx ...` or `python ...`), then run:

```bash
# 1. Discover live tools exposed by the external MCP server
infal caps discover --plugin mcp_plugin.json --json

# 2. Static check & run safe MCP call
infal check safe_mcp_call.pons --plugin mcp_plugin.json --json
infal run safe_mcp_call.pons --plugin mcp_plugin.json

# 3. Verify unsanitized MCP -> SQL sink is blocked at runtime by PLUGIN_TAINT_BLOCK (`[UNTRUSTED]`)
infal run unsafe_mcp_sql.pons --plugin mcp_plugin.json
```
