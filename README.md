# Infal (`v0.49.0` Public Preview)

**English** | **[简体中文](README.zh-CN.md)**

**Infal** is a statically verified, capability-sandboxed programming language built specifically for **AI-authored and autonomous software** — shipped as a **single ~11–13.4 MB zero-dependency executable** for **Windows `x86_64`, Linux `x86_64`, and Linux `ARM64`** (no Rust, LLVM, Python, or Node.js required at runtime).

Its primary syntax is **Bilingual Controlled Natural Language (English & Chinese)** saved directly in **`.infal`** files — readable in seconds by humans and natural for LLMs — backed by a **deterministic compiler that translates concise `#req` rules into JIT-accelerated cross-module contracts and DB/HTTP side-effect checks**, plus multi-core AST mutation adequacy gates, 32-level atomic multi-file patch verification, a zero-copy FastVM + Cranelift JIT, compile-time + runtime taint firewalls, and local (`stdio`) + remote (`Streamable HTTP / SSE`) MCP integration with offline `infal.mcp.lock.json` lockfiles.

---

## Why Another Language? Four Real AI-Coding Failures Infal Catches

When an LLM writes and maintains code autonomously, syntax errors are rarely the real danger. The dangerous failures happen **after ordinary tests turn green**:

| Real AI-Coding Failure | What Usually Happens | What Infal Does Built-In (`v0.49.0`) |
|---|---|---|
| **1. Subtle cross-module math, struct/list & side-effect bugs** | Existing unit tests pass, yet a cross-module formula or struct field calculation is wrong, a duplicate-write path still fires `net.post`, or error paths are never tested. | Write one-line `#req` rules directly in `.infal` (`#req meter.convert: returns (reading - offset) * scale`, `#req call db.exec exactly 1 times`, `#req in duplicate forbid net.post`). The compiler derives contracts over **scalars, lists, maps, and single/multi-line `#struct` types**, probes with **Cranelift JIT acceleration** (e.g., `768/768 EXHAUSTIVELY_PROVED` on `256×256` grids in `4.13s`), verifies DB/HTTP counts/order, and enforces external failure coverage via `--require-checks external_failure_coverage` — **offline with `--no-ai`**. |
| **2. Self-deceiving weak tests** | AI writes buggy fee logic (`* 3` instead of `* 2`), tests only `0` and `1` items, sees `100% passed`, and declares victory. | `infal progress` & `infal review` run module-qualified, diff-focused **multi-core parallel AST mutation adequacy checks** (default 96 mutants, **3.31×** faster) and degenerate-input detection — blocking delivery (`BLOCKED`, `WEAK`, `80%`) with exact surviving mutants. |
| **3. "Fix A, break deep downstream B" or silent test weakening** | AI edits a shared library and breaks an app nested 5 directories deep, or weakens an assertion to make CI green. | `infal verify-patch` supports **atomic multi-file `{ "patches": [...] }` transactions**, auto-discovers upstream importers up to **32 levels deep**, blocks assertion weakening, replays Ed25519-signed frozen acceptance locks, and rolls back atomically before touching disk. |
| **4. Unsafe external tool / MCP integration** | AI glues external MCP responses straight into SQL queries, hangs on stalled servers, or breaks offline CI builds. | Native **Local `stdio` + Remote Streamable HTTP/SSE (`mcp-http-v1`, pure-Rust TLS 1.3)** MCP Client Bridge (`infal.mcp.json`) enforces `#policy: allow_domain`, `${ENV_VAR}` header expansion with zero secret logging, per-call timeouts, mandatory `TAINT_UNTRUSTED` taint floor (**compile-time `TAINT_LEAK` + runtime `PLUGIN_TAINT_BLOCK`**), and **`infal caps lock`** -> secret-free SHA-256 `infal.mcp.lock.json` for zero-subprocess offline/CI verification. |

---

## 30-Second Quickstart (Zero Toolchain Dependencies)

1. Download the single binary for your platform from **[GitHub Releases](https://github.com/unfalltable/infal/releases)** (`v0.49.0`):
   - **Windows `x86_64`**: `infal-v0.49.0-windows-x86_64.exe` (~13.1 MB)
   - **Linux `x86_64`**: `infal-v0.49.0-linux-x86_64` (~13.4 MB)
   - **Linux `ARM64` (`aarch64`)**: `infal-v0.49.0-linux-arm64` (~11.1 MB)
2. Verify the binary and run all **4 live showcase demos**:

```bash
infal --version
python scripts/run-demos.py --infal /path/to/infal
```

You will see four live demonstrations execute end-to-end on your machine:
1. **`examples/01-nl-requirement-guard`** — One-line `#req` / `#需求` declarations (includes runnable English `main_en.infal` and Chinese `main.infal`) verify a 3-parameter cross-module formula and DB/HTTP call order/count rules; on `main_buggy.infal`, `infal check --no-ai` catches **both** the cross-module math counterexample and the forbidden duplicate `net.post` call in one pass.
2. **`examples/02-anti-weak-test`** — A buggy `.infal` billing function whose own unit test passes `100%`, yet `infal progress` & `infal review` catch the weak test and block delivery (`BLOCKED`, `80%`, `WEAK`).
3. **`examples/03-deep-patch-guard`** — A patch against a shared library that passes shallow checks but breaks an importer nested 5 levels deep (`web/src/views/time/form/app.infal`); `infal verify-patch --apply` catches the deep regression and leaves disk unchanged.
4. **`examples/04-mcp-taint-firewall`** — Zero-flag discovery and invocation of an external stdio MCP server via workspace `infal.mcp.json` (`mcpServers` format), followed by Infal's compile-time taint firewall (`TAINT_LEAK`) blocking unsanitized `[UNTRUSTED]` MCP output before `db.exec(...)` can even compile!

---

## Open Benchmark Results (`InfalBench v2.0`, `v0.49.0` Live Blind Run)

Full reproducible harness, 12 tasks, 8 adapters, and sanitized raw logs are published in **[`benchmarks/infalbench/`](benchmarks/infalbench/README.md)** ([`results/v049_head_to_head/report.md`](benchmarks/infalbench/results/v049_head_to_head/report.md)).

**Strictly paired 9-task × 3-turn evolution matrix (72/72 zero-error completed runs)** comparing **Infal (`infal-nl` ZH & `infal-en` EN)** vs. **Python 3.14 (`mypy --strict` + `pytest`)** vs. **TypeScript (Node 24 native ESM)**:

| Model | Target | Paired Tasks | Pass@1 | Final Pass | Avg Repairs | Silent Defect | 3-Turn Evo (Reg Rate) | Mean Tokens (Primer) | Capability Probes |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `doubao-seed-2-1-lite-260915` | **`infal-nl`** | 9/9 | 66.7% | **100.0%** | **0.44** | **0.0%** | 88.9% (7.4%) | 63,438 (2,766) | **100% (9/9)** |
| `doubao-seed-2-1-lite-260915` | **`infal-en`** | 9/9 | 33.3% | **100.0%** | 0.89 | **0.0%** | **100.0% (3.7%)** | 61,008 (2,910) | **100% (9/9)** |
| `doubao-seed-2-1-lite-260915` | `python-strict` | 9/9 | 77.8% | **100.0%** | 0.44 | 0.0% | 88.9% (7.4%) | 39,145 (33) | 0% (0/9) |
| `doubao-seed-2-1-lite-260915` | `typescript` | 9/9 | **100.0%** | **100.0%** | **0.00** | 0.0% | 88.9% (7.4%) | **36,347** (186) | 0% (0/9) |
| `glm-5-3-flash-260828` (`low`) | **`infal-nl`** | 9/9 | 44.4% | 88.9% | 1.33 | **0.0%** | 66.7% (18.5%) | 78,816 (2,766) | **100% (9/9)** |
| `glm-5-3-flash-260828` (`low`) | **`infal-en`** | 9/9 | 22.2% | 88.9% | 1.78 | **0.0%** | **88.9%** (11.1%) | 66,938 (2,910) | **100% (9/9)** |
| `glm-5-3-flash-260828` (`low`) | `python-strict` | 9/9 | **88.9%** | **100.0%** | **0.44** | 0.0% | **88.9% (7.4%)** | **30,060** (33) | 0% (0/9) |
| `glm-5-3-flash-260828` (`low`) | `typescript` | 9/9 | **88.9%** | **100.0%** | 1.11 | 0.0% | 66.7% (14.8%) | 49,229 (186) | 0% (0/9) |

**AI-generated code runtime speed (5-run median, Windows `x86_64`)**:
- `sensor_200k` (200,000 points): Infal **`1.04–1.30 ms`** vs. Node 24 V8 `1.52–4.21 ms` (**1.2×–4.0× faster**) vs. Python 3.14 `12.64–13.53 ms` (**10.5×–12.1× faster**).
- `jobs_32k` (32,768 3-slice jobs): Infal JIT **`0.45–0.57 ms`** vs. Node 24 V8 `0.80–0.99 ms` (**1.4×–2.2× faster**) vs. Python 3.14 `3.89–3.96 ms` (**7.0×–8.8× faster**) *(one GLM `infal-nl` sample missed JIT at `12.35 ms`)*.
- `orders_8k` (8,000 dynamic dict/string rows): Infal `4.38–5.11 ms` vs. Python `2.51–3.75 ms` vs. Node V8 **`1.23 ms`** (end-to-end process wall clock: Infal `43.7–51.8 ms` vs. Python `48.5–51.9 ms` vs. Node `90.6–113.1 ms`).
- Plus 9-target subset-DP patrol planning (`v0.47` JIT list/slice-bool tiers): **`26.20 ms`** (**4.4×** faster than Python `116 ms`, **6.0×** faster than Node `157 ms`).

> *Transparent disclosures*: Tasks 11–12 (`tier_c_02` & `tier_c_03`) hit an API account balance cutoff (`HTTP 403 AccountOverdueError`) during evolution (though `tier_c_02` completed 8/8 Step 0 passes first); `typescript` ran under Node 24 native TS without `tsc` installed (strict signature annotation validator + `test_*` runner); and Infal still pays a clear pretraining cold-start tax in Pass@1 and total tokens (1.5×–2.6×) vs. Python/TypeScript.

---

## What `.infal` Looks Like

Write concise natural-language requirements, capability policies, code, and mock tests in a single `.infal` file (runnable copy in [`examples/01-nl-requirement-guard/main_en.infal`](examples/01-nl-requirement-guard/main_en.infal); see [README.zh-CN.md](README.zh-CN.md) for the 1:1 Chinese Controlled Natural Language version):

```infal
#import "./meter_en.infal" as meter
#policy: allow_table readings
#policy: allow_domain example.invalid

#req meter.convert: returns (reading - offset) * scale
#req call db.exec exactly 1 times
#req in insert call db.exec before net.post
#req in duplicate forbid net.post

#fn report, public, params(id: str, raw: i64), returns i64
  #return meter.save(id, meter.convert(raw, 2, 3))

#test insert
  #mock_cap "db.exec", [{"changes": 1}]
  #mock_cap "net.post", [{"status": 200}]
  #assert report("A", 9) == 21

#test duplicate
  #mock_cap "db.exec", [{"changes": 0}]
  #assert report("A", 9) == 21
```

```bash
infal check main_en.infal --no-ai --json  # Types, effects, JIT contract probing, DB/HTTP checks & symbolic proof
infal test main_en.infal --no-ai --json   # Declarative tests, property tests, deterministic mocks & failure coverage
infal progress main_en.infal --json       # Compiler-computed completion %, stubs, parallel AST mutation & blockers
infal review main_en.infal --json         # 1-minute human ship-risk review card (permission/export/test deltas)
infal caps lock                           # Freeze workspace stdio/HTTP-SSE MCP schemas into offline infal.mcp.lock.json
infal serve app.infal --port 4320         # Async Tokio + TLS 1.3 + Prometheus /metrics + X-Trace-Id + SSE /_stream
infal mcp                                 # Start built-in 19-tool MCP server for Claude Code / Codex / Cursor
```

---

## Honest Status, Scope & Current Limitations

| Dimension | Current State (`v0.49.0` Public Preview) |
|---|---|
| **Distribution** | Zero-dependency single-file binaries for **Windows `x86_64`**, **Linux `x86_64`**, and **Linux `ARM64` (`aarch64`)**. |
| **Requirement & Effect Verification** | Bilingual English (`#req`) & Chinese (`#需求`) over 1–16 typed parameters (scalars, lists, maps, single/multi-line structs), string/Option/Result/quantifier predicates, **Cranelift JIT contract probing**, adaptive budgets, minimal counterexample shrinking, DB/HTTP order/count/forbid checks, and opt-in `--require-checks external_failure_coverage` gate. |
| **Performance** | Cranelift JIT beats both Python (4×–12×) and Node 24 V8 (1.2×–6×) on numerical, multi-slice, and subset-DP workloads; dynamic string/map-heavy loops (`orders_8k`) still compute slower than V8/Python (though total process startup + wall time is already faster than Node). |
| **Ecosystem Strategy** | Native **Local `stdio` + Remote Streamable HTTP/SSE (`mcp-http-v1`, pure-Rust TLS 1.3)** MCP Client Bridge (`infal.mcp.json`) + deterministic offline **`infal caps lock`** — reuse any language's tools under Infal's `#policy` domain/capability sandbox and static+runtime taint firewall. |
| **Known Limitations** | • **Pretraining Cold-Start Tax**: Today's frontier/light LLMs know Python/TS natively and still need ~1.5×–2.6× more tokens and lower Pass@1 on Infal until models see Infal in training or persistent project primers.<br>• **Platform Verification Scope**: Linux ARM64 binary & ARM64 Cranelift JIT are verified via `qemu-aarch64` (20/21 tutorial chapters with `libsqlite3-0:arm64` + ch11 concurrency in clean cross-sysroot), awaiting physical bare-metal ARM64 validation; native **macOS Apple Silicon (ARM64)** binary is not yet built.<br>• **Effect Verification Scope**: Checks mocked scenarios deterministically — real DB transactions, network delivery, and distributed concurrency still require integration tests. |

See [ROADMAP.md](ROADMAP.md) for upcoming `v0.50+` milestones.

---

## What's Inside This Repository

- **[`benchmarks/infalbench/`](benchmarks/infalbench/README.md)** — Reproducible **InfalBench v2.0** (12 tasks, 8 targets, 9 probes, 3 perf workloads + sanitized `v0.49.0` live head-to-head results).
- **[`examples/`](examples/README.md)** — 4 runnable 30-second demos (`python scripts/run-demos.py --infal <path>`).
- **[`docs/REQUIREMENT_INFERENCE.md`](docs/REQUIREMENT_INFERENCE.md)** — Detailed specification of compile-time ZH/EN requirement inference, JIT probing, and DB/HTTP effect constraints.
- **[`docs/tutorial/`](docs/tutorial/README.md)** — Progressive 16-chapter Chinese tutorial with **21/21** automatically verified runnable `.infal` code blocks (`python scripts/verify-tutorial.py --infal <path>`).
- **[`packages/`](packages/README.md)** — Composable `.infal` standard kits (`web_kit`, `data_kit`, `agent_kit`).
- **[`ROADMAP.md`](ROADMAP.md)** & **[`SECURITY.md`](SECURITY.md)** — Public roadmap and private vulnerability reporting.

---

## Licensing & Usage Terms

- **Precompiled Binaries & Official Docs**: Copyright © 2026 `unfalltable` — **All Rights Reserved**, licensed free of charge for **personal learning, technical evaluation, research, internal prototyping, and fair public benchmarking**. Binary redistribution, reverse engineering, or commercial hosting/embedding requires written permission. See [LICENSE](LICENSE) and [TRADEMARKS.md](TRADEMARKS.md).
- **Examples (`examples/`), Kits (`packages/`) & Benchmark Suite (`benchmarks/`)**: Separately licensed under **MIT** so you can freely copy, adapt, reproduce, and audit them.
- **Your Code**: You retain 100% ownership of all `.infal` programs you write with Infal.
- **Core Compiler/VM Source**: Maintained in a separate private repository during the public preview phase.
