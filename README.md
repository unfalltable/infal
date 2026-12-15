# Infal (`v0.42.0` Public Preview)

**English** | **[简体中文](README.zh-CN.md)**

**Infal** is a statically verified, capability-sandboxed programming language built specifically for **AI-authored and autonomous software** — shipped as a **single ~12 MB zero-dependency executable** (no Rust, LLVM, Python, or Node.js required at runtime).

It puts **Bilingual Controlled Natural Language (`.pons`, Chinese & English)** first for LLM comprehension and human auditability (alongside an equivalent orthogonal `.infal` syntax), while enforcing **deterministic compilation, anti-self-deception verification, signed requirement locks, taint firewalls, and native MCP ecosystem integration** underneath.

---

## Why Another Language? Three Real AI-Coding Failures Infal Targets

When an LLM writes and maintains code autonomously, syntax errors are rarely the real danger. The dangerous failures happen **after tests turn green**:

| Real AI-Coding Failure | What Usually Happens | What Infal Does Built-In (`v0.42.0`) |
|---|---|---|
| **1. Self-deceiving weak tests** | AI implements shipping fee `5 + (n-1)*3` instead of `*2`, tests only `fee(0)==0` and `fee(1)==5`, sees `100% passed`, and ships the bug. | `infal progress` & `infal review` run module-qualified, diff-focused AST mutation adequacy checks and degenerate-input detection — blocking delivery (`BLOCKED`, `WEAK`, `80%`) with exact surviving mutants. |
| **2. "Fix A, break B" or silent test weakening** | AI edits a shared library and breaks a 5-directory-deep web app, or weakens an existing assertion to make a patch pass. | `infal verify-patch` auto-discovers upstream importers up to **32 levels deep**, runs pre/post regressions in an isolated sandbox, blocks assertion weakening, replays Ed25519-signed frozen acceptance locks, and rolls back atomically before touching disk. |
| **3. Unsafe external tool / MCP integration** | AI glues external API/MCP responses straight into SQL or shell commands, or loops past API/CPU limits. | Native **MCP Client Bridge (`--plugin`)** mounts external stdio MCP servers under `#底线` (`policy`) capability allowlists, resource budgets, and a mandatory `TAINT_UNTRUSTED` taint floor — blocking unsanitized MCP data before it hits SQL sinks. |

---

## 30-Second Quickstart (Zero Toolchain Dependencies)

1. Download the single binary for your platform from **[GitHub Releases](https://github.com/unfalltable/infal/releases)** (`v0.42.0`):
   - **Windows x86_64**: `infal.exe` (~12.45 MB)
   - **Linux x86_64**: `infal` (~12.80 MB)
2. Verify the binary and run all **3 live showcase demos**:

```bash
infal --version
python scripts/run-demos.py --infal /path/to/infal
```

You will see three live demonstrations execute end-to-end on your machine:
1. **`examples/01-anti-weak-test`** — A buggy Chinese `.pons` billing function whose own unit tests pass `100%`, yet `infal progress` & `infal review` catch the weak test and block delivery (`BLOCKED`, `80%`, `WEAK`).
2. **`examples/02-deep-patch-guard`** — A patch against a shared library that passes shallow checks but breaks an importer nested 5 levels deep (`web/src/views/time/form/app.pons`); `infal verify-patch --apply` catches the deep regression and leaves disk unchanged.
3. **`examples/03-mcp-taint-firewall`** — Live discovery and invocation of an external stdio MCP server from `.pons` via `--plugin`, followed by Infal's runtime taint firewall (`PLUGIN_TAINT_BLOCK`) blocking unsanitized `[UNTRUSTED]` MCP output before `db.exec(...)` can run.

---

## What `.pons` Looks Like

Chinese Controlled Natural Language (`.pons`) and English Controlled Natural Language / orthogonal `.infal` compile to the **exact same AST, static verifier, bytecode VM, and Cranelift JIT**:

```pons
#需求 R-001 "首件 5 元，续件每件 2 元，非正数量为 0"，锁定，验证绑定（函数::算运费，测试::测运费）

#方法 算运费，公开，纯函数，参数（件数: 整数），返回 整数
  #如果 件数 小于等于 0
    #返回 0
  #返回 5 + (件数 - 1) * 2

#测试 测运费
  #断言 算运费(0) 等于 0，说明 "空订单免运费"
  #断言 算运费(1) 等于 5，说明 "首件 5 元"
  #断言 算运费(6) 等于 15，说明 "续件每件 2 元"
```

```bash
infal check fees.pons --json      # Static types, algebraic effects, taint & bounded symbolic proof
infal test fees.pons --json       # Declarative tests, property tests & deterministic capability mocks
infal progress fees.pons --json   # Compiler-computed completion %, stubs, mutation adequacy & blockers
infal review fees.pons --json     # 1-minute human ship-risk review card (permission/export/test deltas)
infal mcp                         # Start built-in 19-tool MCP server for Claude Code / Codex / Cursor
```

---

## Architecture at a Glance

```text
  .pons (Chinese / English Controlled NL)    .infal (Orthogonal Static Syntax)
                        \                        /
                         v                      v
               Unified AST + Static Type, Effect & Charter Checker
            (Bounded Symbolic Prover · Contract Solver · AST Mutator)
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

| Dimension | Current State (`v0.42.0` Public Preview) |
|---|---|
| **Distribution** | Single-file zero-dependency binaries for **Windows x86_64** and **Linux x86_64**. No `rustc`, LLVM, or Node.js required. |
| **Core Language & Verification** | Generics, structs/enums/ADT, traits, closures, `defer`, structured concurrency (`task`/`chan`/`sync`), SQLite WAL, fenced cross-process idempotency (`std.tx`), Cranelift JIT, 19-tool MCP server, and 16-chapter auto-verified tutorial (`21/21` runnable examples). |
| **Performance** | Cranelift JIT accelerates tight numerical loops dramatically (sensor/pathfinding workloads can beat pure Python), while string/map/JSON-heavy business logic is currently slower than Go/Rust/Node and carries taint/budget instrumentation overhead. |
| **Ecosystem Strategy** | Infal is **not** trying to replace PyPI/npm/crates.io by rewriting every library from scratch. Instead, `v0.42.0` introduces a **Native MCP Client Bridge (`--plugin`, `mcp-stdio-v1`)** so `.pons` programs can call external tools written in any language under Infal's security sandbox. |
| **Known Limitations** | • macOS Apple Silicon (ARM64) and Linux ARM64 binaries are not shipped yet.<br>• MCP client currently supports local `stdio` servers only (Streamable HTTP / SSE and declarative `.pons` MCP import syntax are slated for `v0.43`–`v0.44`).<br>• Bounded symbolic proof (`8,192` states default) verifies type/effect/taint/div-zero/stack safety, **not** full business correctness — business rules still require tests, mutation gates, and signed acceptance locks.<br>• Independent multi-model benchmark (`InfalBench`: Infal vs. Python/TypeScript) is planned and not yet published. |

See [ROADMAP.md](ROADMAP.md) for upcoming milestones.

---

## What's Inside This Repository

- **[`examples/`](examples/)** — 3 runnable 30-second demos covering anti-weak-test mutation gating, 5-level deep patch regression protection, and live MCP client + taint firewall (`python scripts/run-demos.py --infal <path>`).
- **[`docs/tutorial/`](docs/tutorial/README.md)** — Progressive 16-chapter Chinese tutorial with **21/21** automatically verified runnable code blocks (`python scripts/verify-tutorial.py --infal <path>`).
- **[`packages/`](packages/README.md)** — Composable `.pons` standard kits (`web_kit`, `data_kit`, `agent_kit`).
- **[`ROADMAP.md`](ROADMAP.md)** — Public release roadmap.
- **[`SECURITY.md`](SECURITY.md)** — Private vulnerability reporting guidelines.

---

## Licensing & Usage Terms

- **Precompiled Binaries & Official Docs**: Copyright © 2026 — **All Rights Reserved**, licensed free of charge for **personal learning, technical evaluation, research, internal prototyping, and fair public benchmarking**. Redistribution of binaries, reverse engineering, or commercial hosting/embedding requires written permission. See [LICENSE](LICENSE) and [TRADEMARKS.md](TRADEMARKS.md).
- **Examples (`examples/`) & Kits (`packages/`)**: Separately licensed under **MIT** so you can freely copy, adapt, and reuse them in your own projects.
- **Your Code**: You retain 100% ownership of all `.pons` / `.infal` programs you write with Infal.
- **Core Compiler/VM Source**: Maintained in a separate private repository during the public preview phase.
