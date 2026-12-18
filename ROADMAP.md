# Infal Public Roadmap

Infal is currently in **Public Preview (`v0.58.0`)**. Our mission is singular: **close the trust gap between "AI wrote the code" and "safe to ship directly to production"** — so even non-programmers operating purely through AI can approve and run real business and autonomous-agent logic safely, without having to read raw source code or rewrite existing systems.

---

## Shipped Milestones (`v0.43.0` – `v0.58.0`)

- **`v0.58.0` — Production Safety Vault, Shadow Traffic Replay & Zero-Code Human Delivery Console**:
  - **`infal shadow`**: Replays real recorded traffic or black-box traces simultaneously through currently active signed bytecode (`baseline`) and AI's new candidate (`candidate`) inside isolated deterministic sandboxes — outputting exact behavior/error/latency diff cards (`SHADOW_SAFE_TO_PROMOTE` vs `SHADOW_DIFF_BLOCKED`) and auto-exporting divergent cases as executable `#测试` regression specs.
  - **Signed `.ibc.json` Production Vault (`infal vault init|stage|promote|rollback|status`) & `infal serve --vault`**: Enforces compile + `#测试` + 0 unconfirmed L2 sign-off + shadow replay + Ed25519 signature before staging, supports zero-downtime hot-swap (`POST /_infal/vault/reload`), and triggers **millisecond automatic circuit-breaker rollback** (`--rollback-on-errors N`) to the previous verified signed revision on runtime traps or PII taint-firewall blocks — automatically generating `auto_regression.infal` from the live failure!
  - **Zero-Code Non-Programmer Delivery Console (`infal studio`)**: Built-in, zero-Node, single-binary Chinese/English web console (`http://127.0.0.1:4330`, CSRF-protected) featuring a top go/no-go ship gate, plain-language `#底线` safety promises, 1-click L2 business decision sign-off, interactive live outcome tryout (`自己填数试算`), shadow traffic diff table, and 1-click Ed25519 promote / instant rollback (raw `.infal` source tucked inside an optional audit drawer).
  - Expanded built-in MCP server to **27 tools** (added read-only `infal_shadow_diff` & `infal_vault_status`, preserving strict draft/confirm & promote authority isolation) and added runnable **Demo 8 (`examples/08-production-vault-and-studio/`)**.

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

## Next Milestones (`v0.59+`)

- **TCB / Verifier Audit Transparency *(Part 1 Shipped: 836-LOC Minimal TCB + 10,000-Iter Fuzzer)***: Hardened `infal-ir::proof` (`836 LOC`, 2 external deps: `ed25519-dalek` & `getrandom`) with 12 compiler-independent invariants, `infal verify --tcb-audit`, and a 10,000-iteration adversarial fuzzer (`10,000/10,000` rejected, `0` panics — see [`docs/TCB_AUDIT_REPORT.md`](docs/TCB_AUDIT_REPORT.md)). Next: external third-party security review of the admission TCB + VM/JIT boundary.
- **Real-World 30-Day Production Dogfooding Case Studies**: Document real live business rules and autonomous operational skills continuously evolved by AI through Infal's Production Vault.
- **Embodied & Edge Skill Admission Kits**: Pre-built `#policy: envelope` and `infal_embed` C/Rust integration templates for deploying AI-evolved higher-level skills safely above real-time robotic controllers.
