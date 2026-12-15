# Infal Public Roadmap

Infal is currently in **Public Preview (`v0.43.0`)**. We prioritize **AI coding
reliability, compile-time requirement & side-effect verification, and open
ecosystem integration (MCP)** over reinventing libraries that already exist in
Python, Node.js, Go, or Rust.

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

## Next (`v0.44`) — Deeper Verification & MCP Ergonomics
- **Adaptive verification probe budgets** so large multi-loop programs scale
  cleanly under `--strict-proof` without hitting fixed per-probe step caps.
- **Complex-type requirement inference** extending `#需求` beyond scalars to
  lists, maps, structs, options, and nested data.
- **Automatic external failure-scenario derivation** (duplicate calls, timeouts,
  DB failures, retries) to further reduce hand-written mock boilerplate.
- **Declarative `.infal` MCP import syntax** & automatic `mcp_config.json`
  discovery.

## Planned (`v0.45+`) — Transport, Platforms & Open Benchmarks
- Remote **Streamable HTTP / SSE** MCP client transport & OAuth auth.
- Native **macOS Apple Silicon (ARM64)** and **Linux ARM64** binary releases.
- Open, reproducible **InfalBench** (multi-model, multi-language evaluation:
  Infal vs. Python/TypeScript across first-pass correctness, silent-bug escape
  rate, multi-turn regression rate, and token cost).
- Cross-request stateful consistency / concurrency invariant verification.
