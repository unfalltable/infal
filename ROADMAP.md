# Infal Public Roadmap

Infal is currently in **Public Preview (`v0.57.1`)**. Our mission is singular: **close the trust gap between "AI wrote the code" and "safe to ship directly to production"** — so even non-programmers operating purely through AI can approve and run real business and autonomous-agent logic safely, without having to read raw source code or rewrite existing systems.

---

## Shipped Milestones (`v0.43.0` – `v0.57.1`)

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

## Actively Building Next (`v0.58.0` — Production Safety Vault & Zero-Code Human Delivery Console)

Now that the compile-time and verification gates are proven across 5-module architectures and deep brownfield repos, `v0.58.0` closes the remaining two gaps between **"AI generated verified code"** and **"non-programmers shipping directly to production"**:

1. **Production Shadow Replay & Signed Auto-Rollback Vault (`infal shadow` + `infal vault` + `infal serve --vault`)**:
   - **`infal shadow`**: Replay real recorded production traffic simultaneously through currently active signed bytecode (`baseline`) and AI's new candidate (`candidate`) inside isolated deterministic sandboxes — outputting an exact behavior/error/latency diff card (`SHADOW_SAFE_TO_PROMOTE` vs `SHADOW_DIFF_BLOCKED`) and auto-exporting divergent cases as `.infal` regression tests.
   - **Signed `.ibc.json` Production Vault & Auto-Rollback**: Enforce Ed25519 certificate verification + 0 unconfirmed L2 checks before promotion, support atomic hot-swap to new signed `.ibc.json` revisions, and auto-rollback to the last known-good signed revision in milliseconds if runtime traps/error thresholds trip — automatically converting the failing black-box trace into an offline regression fixture for the AI to fix.
2. **Zero-Code Non-Programmer Delivery Console (`infal studio` Upgrade)**:
   - Replace the static-directory stub with a built-in, zero-Node, single-binary Chinese/English web console served directly by `infal studio <entry.infal> [--vault <dir>]`:
     - **Plain-Language Safety Promises Card** (what tables/domains/caps the program can and cannot touch);
     - **Live Goal Progress & Real Input→Output Showcase Table** (verify results without reading code);
     - **1-Click L2 Business Choice Cards** (non-programmers pick options and sign off on high-risk assumptions in the browser, backed by live `infal clarify confirm`);
     - **Shadow Traffic Diff + 1-Click Safe Promote / Instant Rollback** (raw `.infal` code tucked away in an optional audit drawer).

---

## Longer-Term Horizon (`v0.59+`)

- **TCB / Verifier Audit Transparency**: Publish an independently auditable minimal Trusted Computing Base (certificate verifier + policy/taint checker) and external fuzzing/soundness audit reports to earn enterprise production trust.
- **Real-World 30-Day Production Dogfooding Case Studies**: Document real live business rules and autonomous operational skills continuously evolved by AI through Infal's Production Vault.
- **Embodied & Edge Skill Admission Kits**: Pre-built `#policy: envelope` and `infal_embed` C/Rust integration templates for deploying AI-evolved higher-level skills safely above real-time robotic controllers.
