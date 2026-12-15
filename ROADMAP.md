# Infal Public Roadmap

Infal is currently in **Public Preview (`v0.42.0`)**. We prioritize **AI coding
reliability, anti-self-deception verification, and open ecosystem integration
(MCP)** over reinventing libraries that already exist in Python, Node.js, Go,
or Rust.

## Shipped (`v0.42.0`)
- Bilingual Controlled Natural Language (`.pons`, Chinese & English) +
  orthogonal static syntax (`.infal`) sharing one AST, static verifier, bytecode
  VM, and Cranelift JIT.
- Zero-dependency single-file binaries for **Windows x86_64** (~12.5 MB) and
  **Linux x86_64** (~12.8 MB) — no `rustc`, LLVM, or Node.js required at runtime.
- Compiler-computed progress & ship-readiness gates (`infal progress`,
  `infal review`) with module-qualified diff-focused mutation testing, signed
  Ed25519 charter locks, and deep 32-level cross-file patch verification
  (`infal verify-patch`).
- 19-tool built-in MCP Server (`infal mcp`) for coding agents + Native MCP
  Client Plugin Bridge (`--plugin`, `mcp-stdio-v1`) mounting external MCP
  servers under Infal's `#底线` policy and `TAINT_UNTRUSTED` taint firewall.
- 16-chapter auto-verified Chinese tutorial (`21/21` runnable examples).

## Next (`v0.43`) — Native MCP Ecosystem Ergonomics
- First-class declarative external MCP import syntax in `.pons` (reducing manual
  JSON manifest boilerplate).
- Offline `#模拟能力` stubbing ergonomics for unspawned MCP tools during fast
  unit/CI runs.
- Automatic discovery of standard `mcp_config.json` / workspace MCP servers.

## Planned (`v0.44+`) — Transport, Platforms & Open Benchmarks
- Remote **Streamable HTTP / SSE** MCP client transport & OAuth auth.
- Native **macOS Apple Silicon (ARM64)** and **Linux ARM64** binary releases.
- Open, reproducible **InfalBench** (multi-model, multi-language evaluation:
  Infal vs. Python/TypeScript across first-pass correctness, silent-bug escape
  rate, multi-turn regression rate, and token cost).
- Batched >500-mutant exhaustive certification and strict CI non-zero exit flags
  for `progress`/`review`.
