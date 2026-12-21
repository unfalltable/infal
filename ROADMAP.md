# Infal Public Roadmap

Infal is currently in **Controlled Production Preview (`v0.59.0` / `main`)**. It is an **AI-native Full-Sentence Controlled Natural-Language programming language (`.infal`, ZH/EN/JA/ES) & verifiable production runtime** focused primarily on application-layer software while extending into safe device & robotics control — closing the trust gap between "AI wrote the code" and "safe to ship directly to production" *(with an optional legacy Python 3 strict-subset `.py` migration bridge for existing teams)*.

---

## Shipped on `main` (Upcoming `v0.60.0`)

- **Full-Sentence `#`-Free Controlled Natural Language & 6 Unified Official Kits**: Opt-in module headers (`程序：...` / `套件：...` / `program: ...`), fluent natural-language clauses, ~65 single-source-of-truth Chinese stdlib/capability verbs, 100% deterministic pure-Rust parsing with zero bundled LLM, fail-closed unmarked-prose rejection, and all 6 official kits (`web_kit`, `data_kit`, `agent_kit`, `auth_kit`, `ledger_kit`, `control_kit`) + Demo 10 (`10/10` passing).
- **Colorless M:N Virtual Threads (`VmFiber`) & Event-Driven OS Netpoller (`epoll` / `kqueue` / `WSAPoll`)**: Execution-scoped M:N fiber scheduler (`10,000` virtual threads in `143 ms`, `2,000` concurrent sleeps in `82 ms`, `300` nested channel/select fibers in `8 ms`) + dedicated OS Netpoller (`1,001` simultaneous live TCP socket fibers in `1,718 ms`, 0 carrier & 0 `BlockingPool` pinning) + `infal serve` Keep-Alive `25,190 req/s` + OS file-lock/SQLite write-gate flash-sale (`354.4 ms`, `0` oversells).
- **Deepened Robotics Real-Time Control**: Virtual-thread non-blocking coarse sleep + precision microsecond spin in `rt.wait_period` (`200 Hz` loop at `1 µs` avg / `38 µs` max jitter, `0` overruns), `rt.stats()` telemetry, fatal uncatchable `rt.max_overruns(n)` (`RT_DEADLINE_OVERRUN`) triggering `failsafe` E-stop, and formally verified `一阶低通滤波` / `安全急停衰减` / `校验心跳新鲜度` primitives in `control_kit`.

## Earlier Shipped Milestones (`v0.43.0` – `v0.59.0`)

- **`v0.59.0` — Optional Legacy Python 3 Strict-Subset Migration Bridge (`.py -> SafeIR`)**:
  - **Zero-Dependency Pure-Rust Migration Bridge**: Compiles standard type-annotated `.py` (`@dataclass`, `Enum`, `Protocol`, `policy(...)`, `@requires`/`@ensures`, `Sensitive[str]`, comprehensions, `match/case`, `try/except`, `with defer():`, `def test_*`, `@property`) directly into canonical `SafeIR` & `.ibc` bytecode, cross-importable with `.infal`.
  - **Fail-Closed Rejection (`PY_SUBSET_REJECTED`)**: Statically rejects dynamic/unsafe Python (`eval`/`exec`/`getattr`/`open`/`import os`/`requests`/`subprocess`/`socket`/`sqlite3`/`ctypes`/`pickle`/`global`/`yield`/`async`/`*args`/`**kwargs`/`sorted(..., key=...)`).
  - **Migration Ergonomics**: `infal primer --lang py`, `infal new/init --lang py`, indentation-safe `infal fmt`, native Cranelift JIT, and Demo 9 (`examples/09-python-strict-subset/`).

- **`v0.58.0` — Production Safety Vault, PII-Safe Traffic Recording, Zero-Code Studio & Open-Source Minimal TCB (`verifier/`)**:
  - **`infal shadow` + `infal serve --record-traffic`**: Captures real production `/api/*` requests as bounded JSONL shadow fixtures while strictly skipping any sensitive-param, PII/SECRET-tainted, or secret-pattern request — then replays them simultaneously through active signed bytecode (`baseline`) and AI's new candidate (`candidate`) to emit `SHADOW_SAFE_TO_PROMOTE` vs `SHADOW_DIFF_BLOCKED` and auto-export `#测试` regressions.
  - **Signed `.ibc.json` Production Vault (`infal vault`) & `infal serve --vault`**: Enforces compile + `#测试` + 0 unconfirmed L2 sign-off + shadow replay + Ed25519 signature before staging, supports zero-downtime hot-swap (`POST /_infal/vault/reload`), and triggers **millisecond automatic circuit-breaker rollback** (`--rollback-on-errors N`) — automatically generating `auto_regression.infal` from the live failure!
  - **Zero-Code Non-Programmer Delivery Console (`infal studio`)**: Pure-Rust zero-Node single-binary EN/ZH console (`http://127.0.0.1:4330`, CSRF-protected) with top ship gate, `12/12` Minimal TCB audit badge, plain-language `#底线` promises, 1-click L2 sign-off, live VM tryout, auto-discovered live-traffic shadow diff, `auto_regression.infal` preview, and 1-click Ed25519 promote / instant rollback.
  - **Production-Ready `infal_embed` C ABI + Python/Node/C SDKs**: Added `infal_embed_load_pbc`, `infal_embed_load_vault`, `infal_embed_reload_vault` (zero-restart in-process hot swap), and `infal_embed_audit_tcb` — all enforcing the 12-invariant TCB + Ed25519 verifier and precompiling bytecode + **Cranelift JIT** on load.
  - **MIT Open-Source Minimal Auditable TCB Verifier (`verifier/`) & MCP Registry Manifest (`mcp/server.json`)**: Extracted the exact **943-LOC** compiler-independent admission verifier (`ed25519-dalek` + `getrandom` only), hardened `TCB-12` to a strict read-only allowlist covering closures, `CallIndirect`, and `CallMethod`, verified **`15/15` red-team attack classes & `10,000/10,000` fuzzer mutations rejected (`0` panics, `0.57s`)**, and published `mcp/server.json` for Official MCP Registry indexing (27 MCP tools + Demo 8).

- **`v0.57.1` — 4-Platform Native Release, Mutable-Array JIT & 4-Pillar Comparative Benchmarks**:
  - Widened Cranelift JIT (`Int64Slice` / `Int64MultiSlice` + `JitListArena` local mutable `List<i64>`) — cutting 9-target subset-DP (`W4_PATROL_DP_9`) by **`11.3×`** (`8.407 ms → 0.744 ms`, **`4.83×` faster than Python 3.14**; all 4/4 compute workloads now outrun Python `4.83×–13.0×`).
  - Published native 4-platform binaries (**Windows `x86_64`**, **macOS Apple Silicon `arm64`**, **Linux `x86_64`**, **Linux `ARM64`**) + `infal_embed` C ABI libraries.
  - Published open reproducible **4-Pillar Comparative Benchmark Suite** ([`benchmarks/v057_comparative/`](benchmarks/v057_comparative/README.md)): 12 executable AI safety/governance scenarios (`12/12` vs `0/12`), 4 bit-exact perf workloads × 5 languages, 3-model V2.1 blind runs (`65` surfaced assumptions vs `0`), and **Pillar 4 hardcore 5-module & 4-level brownfield evolution** (`10/10` defect guards caught + zero-tool isolated blind runs).
- **`v0.57.0` (V2.1) — Static `L0`/`L1`/`L2` Risk Floor, Host-LLM Collaborative Clarification & Dual-Mode Gate**:
  - Transitive static risk floor (`RISK_DOWNGRADE_REJECTED`), 25-tool built-in MCP server (`infal_clarify_scan`/`propose`/`status`, draft/confirm isolation with `PERMISSION_DENIED`), and `SUPERVISED` (L2 human sign-off) vs `AUTONOMOUS` (in-policy `BRAIN_AUTO` zero-stall + policy-breach hard block) dual-mode gate — zero bundled local LLM required.
- **`v0.56.0` (V2.0) — Full-Stack Runtime & Zero-Migration Ecosystem Bridges**:
  - Pure-Rust `wasmi` WebAssembly plugin sandbox (`wasm.call`, `47.8 µs/call`), 1-command `infal caps wrap-py`/`wrap-node`, reverse host embedding (`infal_embed` C/Python/Node SDKs), pooled PostgreSQL/MySQL/Redis drivers, native RFC 6455 WebSocket (`/ws/<fn>`), bare-Linux 5-minute soak (`141,032` ops, `0` errors, flat RSS), columnar `List<Map>` Cranelift JIT (`7.02×` speedup), VS Code extension + LSP, and recursive SHA-256 `infal pkg` locks.
- **`v0.54.0` – `v0.55.0` (V1.0) — Project Goal Constitution, Anti-Drift Auditor & Quality-First Multilingual Primers**:
  - `infal goal` (`init`/`lock`/`status`/`drift`/`showcase`) with 6-class drift detection and live VM Human Outcome Showcase; 4-language (`en`/`zh`/`ja`/`es`) pure Controlled NL Golden Primers lifting `InfalBench v2.0` Pass@1 to `60%–88.9%` (`0.0%` silent defects).
- **`v0.43.0` – `v0.53.0` — Core Language, `#req` Prover, Parallel Mutator, Atomic Multi-File Patch & Cloud MCP**:
  - Unified 4-language Controlled NL surface (`#trait`/`#impl`, `#watch`/`#failsafe`/`#policy: envelope`), bilingual `#req` symbolic/JIT probing, multi-core AST mutation gate, 32-level deep atomic `verify-patch`, compile-time/runtime taint firewall, Streamable HTTP/SSE MCP bridge, and Ed25519 bytecode/charter signing.

---

## Next Milestones (`v0.60+` — Path to Production GA)

- **Multi-OS 24–72h Endurance Soak & Zero-Leak Verification**: Extended soak testing across Linux (`epoll`), macOS (`kqueue`), and Windows (`WSAPoll`) covering `infal serve`, M:N virtual threads, Netpoller sockets, and SQLite/PG/Redis pools to certify flat RSS and zero FD/handle leaks.
- **Production Operations Hardening**: Graceful in-flight request draining on shutdown, structured JSON access logging, Prometheus metrics & OpenTelemetry trace integration, commercial binary code-signing (Windows/macOS), and expanded non-string map keys (`Map<i64, V>`).
- **Richer Pure-`.infal` Application & Control Ecosystem (`packages/`)**: Expand composable official standard kits (auth/HMAC/RBAC, commercial ledgers & state machines, device/robotics control, webhook/scheduler kits) and real-world 30-day production dogfooding case studies.
- **Independent Third-Party Security Review**: Commission external review of the MIT open-source admission TCB (`verifier/`) plus the VM/JIT execution boundary (`infal-vm`, `infal-jit`).
