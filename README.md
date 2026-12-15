# Infal (`v0.44.0` Public Preview)

**English** | **[简体中文](README.zh-CN.md)**

**Infal** is a statically verified, capability-sandboxed programming language built specifically for **AI-authored and autonomous software** — shipped as a **single ~12.7 MB zero-dependency executable** (no Rust, LLVM, Python, or Node.js required at runtime).

Its primary syntax is **Controlled Natural Language (Chinese & English)** saved directly in **`.infal`** files — readable in seconds by humans and natural for LLMs — backed by a **deterministic compiler that translates concise natural-language requirements (scalars, lists, maps, and `#数据结构` structs) into executable cross-module contracts and DB/HTTP side-effect checks**, plus mutation adequacy gates, deep cross-file patch verification, a bytecode FastVM with Cranelift JIT, compile-time + runtime taint firewalls, and zero-flag workspace MCP integration (`infal.mcp.json`).

---

## Why Another Language? Four Real AI-Coding Failures Infal Catches

When an LLM writes and maintains code autonomously, syntax errors are rarely the real danger. The dangerous failures happen **after ordinary tests turn green**:

| Real AI-Coding Failure | What Usually Happens | What Infal Does Built-In (`v0.44.0`) |
|---|---|---|
| **1. Subtle cross-module math, struct/list & side-effect bugs** | Existing unit tests pass, yet a cross-module formula or struct field calculation is wrong, a duplicate-write path still fires `net.post`, or error paths are never tested. | Write one-line `#需求` rules directly in `.infal` (`仪表.换算：返回（读数减去偏差）乘以倍率`, `算总额：返回 订单的单价 乘以 订单的数量`, `在 重复 中禁止调用 net.post`). The compiler automatically derives contracts over **scalars, lists, maps, and structs**, probes with adaptive tiered budgets + minimal counterexample shrinking, verifies DB/HTTP counts/order, and flags untested external failure/duplicate paths (`externalFailureCoverage`) — **offline with `--no-ai`**. |
| **2. Self-deceiving weak tests** | AI writes buggy fee logic (`* 3` instead of `* 2`), tests only `0` and `1` items, sees `100% passed`, and declares victory. | `infal progress` & `infal review` run module-qualified, diff-focused AST mutation adequacy checks and degenerate-input detection — blocking delivery (`BLOCKED`, `WEAK`, `80%`) with exact surviving mutants. |
| **3. "Fix A, break deep downstream B" or silent test weakening** | AI edits a shared library and breaks an app nested 5 directories deep, or weakens an assertion to make CI green. | `infal verify-patch` auto-discovers upstream importers up to **32 levels deep**, runs pre/post regressions in an isolated sandbox, blocks assertion weakening, replays Ed25519-signed frozen acceptance locks, and rolls back atomically before touching disk. |
| **4. Unsafe external tool / MCP integration** | AI glues external MCP responses straight into SQL queries, or hangs forever on a stalled tool server. | Native **MCP Client Bridge** (auto-discovered from standard Claude/Cursor `infal.mcp.json` or explicit `--plugin`) enforces per-call timeouts, `#底线` capability budgets, and a mandatory `TAINT_UNTRUSTED` taint floor — blocking unsanitized MCP data flowing into `db.exec(...)` at **compile time (`TAINT_LEAK`)** and at runtime (`PLUGIN_TAINT_BLOCK`). |

---

## 30-Second Quickstart (Zero Toolchain Dependencies)

1. Download the single binary for your platform from **[GitHub Releases](https://github.com/unfalltable/infal/releases)** (`v0.44.0`):
   - **Windows x86_64**: `infal-v0.44.0-windows-x86_64.exe`
   - **Linux x86_64**: `infal-v0.44.0-linux-x86_64`
2. Verify the binary and run all **4 live showcase demos**:

```bash
infal --version
python scripts/run-demos.py --infal /path/to/infal
```

You will see four live demonstrations execute end-to-end on your machine:
1. **`examples/01-nl-requirement-guard`** — One-line Chinese `#需求` declarations verify a 3-parameter cross-module formula and DB/HTTP call order/count rules; on `main_buggy.infal`, `infal check --no-ai` catches **both** the cross-module math counterexample and the forbidden duplicate `net.post` call in one pass.
2. **`examples/02-anti-weak-test`** — A buggy `.infal` billing function whose own unit test passes `100%`, yet `infal progress` & `infal review` catch the weak test and block delivery (`BLOCKED`, `80%`, `WEAK`).
3. **`examples/03-deep-patch-guard`** — A patch against a shared library that passes shallow checks but breaks an importer nested 5 levels deep (`web/src/views/time/form/app.infal`); `infal verify-patch --apply` catches the deep regression and leaves disk unchanged.
4. **`examples/04-mcp-taint-firewall`** — Zero-flag discovery and invocation of an external stdio MCP server via workspace `infal.mcp.json` (`mcpServers` format), followed by Infal's compile-time taint firewall (`TAINT_LEAK`) blocking unsanitized `[UNTRUSTED]` MCP output before `db.exec(...)` can even compile!

---

## What `.infal` Looks Like

Write concise natural-language requirements and code in a single `.infal` file (see [docs/REQUIREMENT_INFERENCE.md](docs/REQUIREMENT_INFERENCE.md)):

```infal
#引入 "./meter.infal" 作为 仪表
#底线：允许表 readings
#底线：允许域名 example.invalid

#需求 仪表.换算：返回（读数减去偏差）乘以倍率
#需求 调用 db.exec 恰好 1 次
#需求 在 新增 中先调用 db.exec 再调用 net.post
#需求 在 重复 中禁止调用 net.post

#方法 上报，参数（编号: 文本，原始值: 整数），返回 整数
  #返回 仪表.保存(编号, 仪表.换算(原始值, 2, 3))
```

```bash
infal check main.infal --no-ai --json  # Types, effects, requirement inference, DB/HTTP checks & symbolic proof
infal test main.infal --no-ai --json   # Declarative tests, property tests & deterministic mocks
infal progress main.infal --json       # Compiler-computed completion %, stubs, mutation adequacy & blockers
infal review main.infal --json         # 1-minute human ship-risk review card (permission/export/test deltas)
infal mcp                              # Start built-in 19-tool MCP server for Claude Code / Codex / Cursor
```

> *Compatibility note*: All source files use `.infal` (and `.infal.md` for executable Markdown). The compiler detects Chinese/English controlled natural language or orthogonal syntax automatically from file content, and silently keeps backward compatibility with legacy `.pons` files.

---

## Architecture at a Glance

```text
           .infal (Chinese / English Controlled Natural Language)
                                    |
                                    v
        Unified AST + Requirement Inference + Static Type/Effect/Charter Checker
     (Multi-Param Contract Prober · DB/HTTP Effect Checker · AST Mutator · Symbolic Prover)
                                    |
                                    v
              Signed Proof-Carrying Bytecode (.ibc) + Policy Constitution
                                    |
          +-------------------------+-------------------------+
          v                         v                         v
     FastVM + Cranelift JIT    infal serve (HTTP/TLS)    Zero-Trust Plugin Router
     (Deterministic Replay)    (CORS/Auth/RateLimit)     (Stdlib · SQLite · Native MCP Client)
```

---

## Honest Status, Scope & Current Limitations

We believe early users deserve clear boundaries rather than inflated claims:

| Dimension | Current State (`v0.44.0` Public Preview) |
|---|---|
| **Distribution** | Single-file zero-dependency binaries for **Windows x86_64** and **Linux x86_64**. No `rustc`, LLVM, or Node.js required. |
| **Requirement & Effect Verification** | Supports 1–16 typed parameters across **scalars, lists (`列表<T>`), string-keyed maps (`字典<文本, V>`), and `#数据结构` structs**, adaptive tiered probe budgets (`200k -> 1.5M -> 8M`, 80M cumulative / 4s wall cap), minimal list/struct counterexample shrinking, DB/HTTP count/order/forbid rules, and automatic `externalFailureCoverage` advisories for untested error/duplicate/empty external paths. Reports `PROBE_BUDGET_EXCEEDED`, `REQUIREMENT_NOT_TESTED`, and `NO_VALID_INPUTS` explicitly instead of passing silently. |
| **Performance** | Cranelift JIT accelerates tight numerical loops dramatically (sensor/pathfinding workloads can beat pure Python), while string/map/JSON-heavy business logic is currently slower than Go/Rust/Node and carries taint/budget instrumentation overhead. |
| **Ecosystem Strategy** | Infal is **not** trying to replace PyPI/npm/crates.io by rewriting every library from scratch. Instead, the **Native MCP Client Bridge (`infal.mcp.json` / `--plugin`, `mcp-stdio-v1`)** lets `.infal` programs call external tools written in any language under Infal's timeouts, capability policy, and compile-time + runtime taint firewall. |
| **Known Limitations** | • Exhaustive probing of very large multi-loop grids (e.g., 768 grids up to `256×256` without JIT in the prober) still hits the adaptive cumulative safeguard (`80M` steps / `4s`) and reports `PROBE_BUDGET_EXCEEDED` honestly.<br>• Effect verification checks mocked scenarios deterministically — real DB transactions, network delivery, and multi-process concurrency still require integration tests.<br>• macOS Apple Silicon (ARM64) and Linux ARM64 binaries are not shipped yet.<br>• MCP client currently supports local `stdio` servers only (`Streamable HTTP / SSE` planned next).<br>• Independent multi-model benchmark (`InfalBench`: Infal vs. Python/TypeScript) is planned and not yet published. |

See [ROADMAP.md](ROADMAP.md) for upcoming milestones.

---

## What's Inside This Repository

- **[`examples/`](examples/README.md)** — 4 runnable 30-second demos (`python scripts/run-demos.py --infal <path>`).
- **[`docs/REQUIREMENT_INFERENCE.md`](docs/REQUIREMENT_INFERENCE.md)** — Detailed specification of compile-time Chinese requirement inference, cross-module math verification, and DB/HTTP effect constraints.
- **[`docs/tutorial/`](docs/tutorial/README.md)** — Progressive 16-chapter Chinese tutorial with **21/21** automatically verified runnable `.infal` code blocks (`python scripts/verify-tutorial.py --infal <path>`).
- **[`packages/`](packages/README.md)** — Composable `.infal` standard kits (`web_kit`, `data_kit`, `agent_kit`).
- **[`ROADMAP.md`](ROADMAP.md)** & **[`SECURITY.md`](SECURITY.md)** — Public roadmap and private vulnerability reporting.

---

## Licensing & Usage Terms

- **Precompiled Binaries & Official Docs**: Copyright © 2026 `unfalltable` — **All Rights Reserved**, licensed free of charge for **personal learning, technical evaluation, research, internal prototyping, and fair public benchmarking**. Binary redistribution, reverse engineering, or commercial hosting/embedding requires written permission. See [LICENSE](LICENSE) and [TRADEMARKS.md](TRADEMARKS.md).
- **Examples (`examples/`) & Kits (`packages/`)**: Separately licensed under **MIT** so you can freely copy, adapt, and reuse them in your own projects.
- **Your Code**: You retain 100% ownership of all `.infal` programs you write with Infal.
- **Core Compiler/VM Source**: Maintained in a separate private repository during the public preview phase.
