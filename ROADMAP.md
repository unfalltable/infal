# Infal Public Roadmap

Infal is currently in **Public Preview (`v0.44.0`)**. We prioritize **AI coding
reliability, compile-time requirement & side-effect verification, and open
ecosystem integration (MCP)** over reinventing libraries that already exist in
Python, Node.js, Go, or Rust.

## Shipped (`v0.44.0`)
- **Adaptive Verification Probe Budgets**: Complexity-first input ordering +
  3-tier adaptive per-probe escalation (`200k -> 1.5M -> min(declared, 8M)`)
  bounded by cumulative step (`80M`) and wall-clock (`4s`) safeguards — scaling
  cleanly on multi-loop programs while still reporting `PROBE_BUDGET_EXCEEDED`
  honestly when truly exhausted.
- **Complex-Type Natural-Language `#需求` Inference**: Extends deterministic
  Chinese requirement inference beyond scalars to `列表<T>`, `字典<文本, V>`, and
  `#数据结构` structs (`订单.单价` / `订单的单价`, `返回值.字段` conjunctions,
  `长度`/`总和`/`最小值`/`最大值`/`包含键` + map index, and list/struct counterexample shrinking).
- **Compile-Time `CapCall` Sink Taint Firewall**: Static `infal check` now blocks
  unsanitized `TAINT_UNTRUSTED` / `TAINT_PII` / `TAINT_SECRET` flows into SQL,
  HTTP, shell, file, robot, and plugin `mustBeClean` sinks (`TAINT_LEAK`) before
  any bytecode runs, backed by runtime `PLUGIN_TAINT_BLOCK`.
- **Zero-Flag Workspace `infal.mcp.json` Auto-Discovery**: Automatically loads
  Claude/Cursor-compatible `{ "mcpServers": { ... } }`, multi-plugin, and single
  plugin manifests across CLI/test/serve/vm (with `--no-workspace-plugins` opt-out).
- **External Failure-Scenario Coverage (`externalFailureCoverage`)**: Flags
  happy-path-only mocked DB/HTTP/MCP suites missing `error_injection`,
  `zero_changes_or_duplicate` (`changes: 0`), or `empty_result` (`[]`) tests with
  `#待实现`-marked `#测试` scaffolds.

## Shipped (`v0.43.0`)
- Unified **`.infal`** source surface for Chinese & English Controlled Natural
  Language (detecting syntax by content, with silent backward compatibility for
  legacy `.pons` files).
- **Compile-time Natural-Language Requirement & Effect Verification**:
  1–16 typed scalar parameters (`整数`/`小数`/`布尔`/`文本`), conditional
  branches, aliased cross-module formulas, and declarative DB/HTTP call count,
  ordering, and prohibition checks preserved in signed frozen locks.
- **Anti-Self-Deception Gates**: Compiler-computed `infal progress` &
  `infal review` with module-qualified diff-focused mutation testing (up to
  4,096 mutants), signed Ed25519 charter locks, and deep 32-level cross-file
  patch verification (`infal verify-patch`).
- **19-Tool Built-In MCP Server (`infal mcp`) + Hardened Native MCP Client
  Bridge (`--plugin`, `mcp-stdio-v1`)** with dedicated I/O worker timeouts,
  `#底线` policy budgets, and mandatory `TAINT_UNTRUSTED` return taint floor.
- Zero-dependency single-file binaries for **Windows x86_64** and
  **Linux x86_64**, plus 16-chapter auto-verified tutorial (`21/21` runnable
  examples).

## Planned (`v0.45+`) — Transport, Platforms & Open Benchmarks
- JIT-accelerated contract probing for very large multi-loop finite domains.
- Remote **Streamable HTTP / SSE** MCP client transport & OAuth auth.
- Native **macOS Apple Silicon (ARM64)** and **Linux ARM64** binary releases.
- Open, reproducible **InfalBench** (multi-model, multi-language evaluation:
  Infal vs. Python/TypeScript across first-pass correctness, silent-bug escape
  rate, multi-turn regression rate, and token cost).
- Cross-request stateful consistency / concurrency invariant verification.
