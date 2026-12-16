# Infal Public Roadmap

Infal is currently in **Public Preview (`v0.53.0`)**. We prioritize **AI coding
reliability, pure multilingual Controlled Natural Language clarity, compile-time
requirement & side-effect verification, fast native Cranelift JIT + FastVM
execution, and open ecosystem integration (MCP)** over reinventing libraries
that already exist in Python, Node.js, Go, or Rust.

## Shipped (`v0.50.0` – `v0.53.0`) — Pure Multilingual Controlled NL, Low-Token AI DX, FastVM/JIT & SQLite Endurance
- **`v0.50.0` — Unified Multilingual Controlled NL & 5 Missing Primitives**:
  - Added `#trait`/`#impl` (`#特征`/`#实现`), `#watch`/`#unwatch` (`#监听`/`#取消监听`), `#failsafe` (`#故障兜底`), and `#policy: envelope` (`#底线：安全包络`) directly to Controlled NL.
  - Expanded Controlled NL keywords, types, qualifiers, and connectors across **4 languages (`en`, `zh`, `ja`, `es`)**, added `#let mut` (`#令 可变` / `#定数 可変` / `#sea mut`) and `map.new()`/`list.new()`.
  - Deprecated legacy orthogonal brace syntax (`LEGACY_ORTHOGONAL_SYNTAX_REJECTED` by default across CLI/LSP/MCP; opt-in `--allow-legacy-orthogonal` escape hatch).
- **`v0.51.0` — Compact Multilingual Primer & High-Frequency Turn-0 Auto-Repair**:
  - Replaced legacy orthogonal snippets in `infal primer` with pure Controlled NL across `--lang en|zh|ja|es` (**<3.6 KB** each, >55% smaller than full NL spec).
  - Added 1-hunk machine-applicable `repairPatch` emissions for top Turn-0 errors (`IMMUTABILITY_ERROR`, postcondition local-var misuse → `result`/`返回值`, and space-free Chinese `非...` negation).
- **`v0.52.0` — FastVM Superinstructions + Monomorphic Field IC & Widened Cranelift JIT**:
  - Added fused `AddIntConst`, `CmpJmp`, `CmpIntConstJmp`, `CmpStrConstJmp`, `MapFieldStrEqJmp`, and op+`Copy` superinstructions plus a per-PC monomorphic map field-index inline cache — accelerating dynamic dict/string **`orders_8k` 9-run median from `6.573 ms` to `3.485 ms` (`1.89×` faster, min `3.193 ms`)**.
  - Widened Cranelift `Int64MultiSliceRecord` / `Int64SliceRecord` for non-empty `MapNew` + conditional `MapSet` record builders, read-only local constant `List<i64>` tables, and direct `map.new()`/`list.new()` lowering — raising AI `jobs_32k` JIT eligibility to **9/9 (`100%`)** (`125.9×` kernel speedup on `v8` + constant table, bit-for-bit `--no-jit` parity).
- **`v0.53.0` — Sustained `infal serve` + SQLite Endurance & Tri-Platform Release**:
  - Verified 90-second concurrent `infal serve` + SQLite stress (**16 workers, 110,132 mixed writes+reads, 0 errors, `1,221.4 req/s`, P50 `3.60 ms`, P95 `44.17 ms`, 18/18 `/metrics` checks, live SSE `/_stream`, 100% exact SQLite consistency**).
  - Migrated the last 3 tutorial chapters to pure Controlled NL (**21/21** pass across Windows `x86_64`, Linux `x86_64`, and Linux `ARM64` via `qemu-aarch64`).

## Shipped (`v0.49.0`) — Open Multi-Model Cross-Language Benchmark (`InfalBench v2.0`)
- Published reproducible **InfalBench v2.0** ([`benchmarks/infalbench/`](benchmarks/infalbench/README.md)) with 12 tasks, 8 adapters, 9 red-team capability probes, 3 perf workloads, and sanitized live head-to-head results across two model families.

## Shipped (`v0.47.0` – `v0.48.0`) — Cloud MCP (Streamable HTTP/SSE), Offline Locks & JIT List/DP Tiers
- Added pure-Rust TLS 1.3 Streamable HTTP/SSE MCP client (`mcp-http-v1`), SHA-256 offline `infal caps lock`, Prometheus `/metrics`, `X-Trace-Id`, SSE `/api/<fn>/_stream`, and Cranelift JIT list/slice-bool tiers (9-target subset-DP patrol planning at `26.20 ms`).

## Shipped (`v0.43.0` – `v0.46.0`) — Bilingual `#req` Inference, JIT Probing, Parallel Mutator & Atomic Multi-File Patch
- Unified `.infal` surface, bilingual `#req`/`#需求` inference with Cranelift JIT probing (`768/768` in `4.13s`), multi-core AST mutation adequacy gate (`3.31×` faster), atomic multi-file `verify-patch` up to 32 levels deep, compile-time + runtime taint firewall, and Ed25519 charter locks.

## Planned (`v0.54+`)
- Native **macOS Apple Silicon (ARM64)** binary build and physical bare-metal Linux ARM64 multi-threaded verification.
- Fresh live multi-model `InfalBench v2.0` leaderboard re-run on `v0.53+` (measuring compact Primer + `repairPatch` Pass@1/Token gains across Claude, GPT, Gemini, DeepSeek, Doubao, GLM).
- Multi-hour sustained `infal serve` soak testing with bounded SQLite/Postgres connection pools and RSS plateau verification.
- Cross-request stateful consistency & distributed concurrency invariant verification.
