# Demo 06: Smooth Cross-Language Ecosystem Bridge (`infal caps wrap-py` + Static Taint Firewall + `infal-embed`)

Demonstrates how Infal smoothly consumes existing Python/Node libraries and embeds safely into host languages:

1. **1-command zero-boilerplate wrapping**:
   ```bash
   infal caps wrap-py pricing_lib.py --name pricing
   ```
   Generates a zero-dependency MCP stdio wrapper under `.infal/wrappers/`, registers it in `infal.mcp.json`, and runs live capability discovery.
2. **Zero-flag call from Controlled Natural Language**:
   ```bash
   infal run call_python.infal --no-ai
   ```
   Calls `mcp.pricing.calc_shipping(4, 真)` and prints `PY_SHIPPING_CENTS:2100`.
3. **Compile-time taint firewall**:
   ```bash
   infal check unsafe_py_to_sql.infal --no-ai --json
   ```
   Every return value from wrapped Python/Node/MCP/Wasm code carries a mandatory `[UNTRUSTED]` taint floor; concatenating it into `db.exec(...)` is rejected at compile time with `TAINT_LEAK`.
4. **Reverse host embedding (`sdks/python/infal_embed.py` + `infal_embed.dll`/`.so`)**:
   Host Python/Node/C apps can also call compiled `.infal` modules in-process while enforcing Infal's `#底线` policy and PII firewall.
