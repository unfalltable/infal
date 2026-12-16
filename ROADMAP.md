# Infal Public Roadmap

Infal is currently in **Public Preview (`v0.49.0`)**. We prioritize **AI coding
reliability, compile-time requirement & side-effect verification, fast native
Cranelift JIT execution, and open ecosystem integration (MCP)** over
reinventing libraries that already exist in Python, Node.js, Go, or Rust.

## Shipped (`v0.49.0`) — Open Multi-Model Cross-Language Benchmark (`InfalBench v2.0`)
- **Reproducible `InfalBench v2.0`** ([`benchmarks/infalbench/`](benchmarks/infalbench/README.md)):
  - Expanded to **12 tasks** (Tier A/B/C, up to 4-layer cross-module architectures), **8 target adapters** (adding `infal-en` English Controlled NL and Node 24 native `typescript` alongside `infal-nl`, `infal-orth`, `python-bare`, `python-strict`, `ailang`, `vera`), **9 red-team capability probes**, and **3 performance workloads** (`sensor_200k`, `orders_8k`, `jobs_32k`).
  - Published live blind head-to-head results across two distinct model families (`doubao-seed-2-1-lite-260915` & `glm-5-3-flash-260828`) with full sanitized `results.jsonl`, `summary.csv`, `summary.json`, and candid disclosure of strengths (`0.0%` silent-bug escape, `100%` capability probe blocking, `1.2x-12x` JIT speedups over Node/Python) AND remaining gaps (Primer/Pass@1 cold-start tax vs. pretrained Python/TS, dynamic dict/string compute overhead, and API balance cutoff on tasks 11–12).
- **Tri-Platform Zero-Dependency Releases**: Single-file binaries for **Windows `x86_64`**, **Linux `x86_64`**, and **Linux `ARM64` (`aarch64-unknown-linux-gnu`)** with native ARM64 Cranelift JIT support.

## Shipped (`v0.48.0`) — Cloud MCP (Streamable HTTP / SSE), Offline Locks & Observability
- **Remote Streamable HTTP / SSE MCP Client (`mcp-http-v1`)**: Pure-Rust `rustls` TLS 1.3 transport in `infal.mcp.json` (`"url": "https://..."`, `${ENV_VAR}` header expansion with zero secret logging, `Mcp-Session-Id` tracking), strictly gated by `#policy: allow_domain` and mandatory `TAINT_UNTRUSTED` taint floor.
- **Deterministic Offline Capability Lockfile (`infal caps lock`)**: Freezes workspace MCP capability signatures and taint contracts into secret-free, SHA-256-verified `infal.mcp.lock.json` (`MCP_LOCK_TAMPERED` on tamper) so offline/CI `check`, `test`, `mutate`, `progress`, `review`, and `infal mcp` verify external MCP calls with zero subprocess spawning.
- **Production Service Observability & SSE Streaming (`infal serve`)**: Added Prometheus text metrics (`/_infal/metrics?format=prometheus`, `/_infal/metrics.prom`, `/metrics`) with 12-bucket latency histograms, trap counters, JIT compiled count, `X-Trace-Id` correlation, and SSE streaming (`/api/<fn>/_stream` & `Accept: text/event-stream`).

## Shipped (`v0.47.0`) — FastVM Zero-Copy & Cranelift JIT List/DP Expansion
- **Cranelift JIT List & Slice-Bool Tiers**: Added 9 budget- and memory-quota-checked C-ABI helpers (`list.contains`, `list.index_of`, `list.sum`, `list.min`/`max`, `list.concat`, `list.slice`, `list.reverse`) and `Int64List` / `Int64SliceBool` / `Int64MultiSliceBool` JIT tiers — accelerating 9-target subset-DP patrol planning to **`26.20 ms`** (1.61x faster than v0.45; **4.4x faster than Python**, **6.0x faster than Node.js**).
- **FastVM Superinstructions & Zero-Copy Hot Paths**: Added `FastOp::MapAddInt` (single-lookup in-place map counter increment), `FastOp::RegexMatchConst` (compile-time pre-compiled regex fusion), zero-copy list ops, single-byte `str.split` pre-sizing, and pre-sized compact JSON serialization.

## Shipped (`v0.46.0`) — Bilingual EN/ZH Controlled NL & AI Protocol Polish
- **English Controlled Natural-Language `#req` Parity**: Full English `#req` formula and DB/HTTP effect requirement inference (`#req meter.convert: returns (reading - offset) * scale`, `#req call db.exec exactly 1 times`, `#req in duplicate forbid net.post`) plus extended string (`contains`/`starts_with`/`ends_with`), `Option`/`Result` (`is_some`/`is_ok`), and bounded list quantifier (`all`/`any`) predicates in both English and Chinese.
- **Multi-Line `#struct` & SSOT Verification**: Indented struct blocks (with `@sensitive`), workspace `infal.mcp.json` parity inside `infal mcp` (with self-recursion guard), `infal suggest` `mcp.*` recommendations, `infal context` enriched with derived contracts + external failure hints, and automated compile verification of all `ALL_NL_ACTION_SPECS` catalog examples.

## Shipped (`v0.45.0`) — JIT Contract Probing, Parallel Mutator & Multi-File Atomic Patch
- **Cranelift JIT-Accelerated Contract Probing**: Injected JIT probing into `infal check` / `infal test`, taking complex finite-domain grid checks (768 grids up to `256x256`) from `243/768 PROBE_BUDGET_EXCEEDED` to **`768/768 EXHAUSTIVELY_PROVED` in `4.13s`**.
- **Deterministic Multi-Core AST Mutation Engine**: Parallelized `infal mutate` / `progress` / `review` via `std::thread::scope` (default budget doubled `48 -> 96`, **3.31x** faster, deterministic index-ordered output).
- **Multi-File Atomic `verify-patch` & Strict External Failure Gate**: Atomic multi-file `{ "patches": [...] }` sandbox verification with rollback, `--require-checks external_failure_coverage` hard gate, and exact `i64`/`f64` AOT numeric parity.

## Shipped (`v0.43.0` – `v0.44.0`)
- Unified `.infal` surface, complex-type `#需求` inference, compile-time + runtime `CapCall` taint firewall (`TAINT_LEAK` / `PLUGIN_TAINT_BLOCK`), zero-flag workspace `infal.mcp.json`, 32-level deep cross-file patch guard, Ed25519 anti-ratchet charter locks, and 16-chapter auto-verified tutorial (`21/21`).

## Planned (`v0.50+`)
- Native **macOS Apple Silicon (ARM64)** binary build and physical bare-metal Linux ARM64 multi-threaded verification.
- Dynamic object/string/map JIT specialization to close the remaining compute gap vs. V8/Python on map/string-heavy loops (`orders_8k`).
- Frontier-model `InfalBench v2.0` leaderboard (Claude, GPT, Gemini, DeepSeek, Doubao, GLM) across all 12 tasks + long-horizon 10-step evolution.
- Cross-request stateful consistency & distributed concurrency invariant verification.
