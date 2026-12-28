# Infal — An AI-Native Full-Sentence Natural-Language Programming Language & Verifiable Runtime (`v0.60.0`)

[![Open-Core TCB Verifier CI](https://github.com/unfalltable/infal/actions/workflows/open-core-ci.yml/badge.svg)](https://github.com/unfalltable/infal/actions/workflows/open-core-ci.yml)
[![Verifier & Specs License: MIT](https://img.shields.io/badge/Verifier%20%26%20Specs-MIT-green.svg)](OPEN_CORE.md)

**English** | **[简体中文](README.zh-CN.md)** | **[Open-Core Boundary (`OPEN_CORE.md`)](OPEN_CORE.md)** | **[Break-the-Gatekeeper Challenge](challenges/break-the-gatekeeper/README.md)**

**Infal** is an **AI-native programming language written in 4-language Full-Sentence Controlled Natural Language (`.infal`: Chinese, English, Japanese, Spanish)** paired with a **verifiable pure-Rust production runtime** — built so AI writes and evolves production software while humans inspect plain-language intent, verify real outcomes, and ship safely without reading raw low-level code. Shipped as a **single ~13–17 MB zero-dependency executable** (plus embeddable C ABI library `infal_embed` with Cranelift JIT & Vault hot-reload) with **zero bundled local LLM required**, natively built across **Windows `x86_64`**, **Linux `x86_64`**, **Linux `ARM64` (`aarch64`)**, and **macOS Apple Silicon (`arm64`)**.

> **Single Primary Identity**: Infal is an **application-layer-first programming language** (HTTP/TLS/WebSocket services, commercial billing/ERP/data systems, multi-agent workflows, CLI/automation tools) extending downward into **safe device & robotics control** (`std.bytes`, `std.rt` periodic loops, `rt.stats`, fatal `RT_DEADLINE_OVERRUN` + watchdogs, hard safety envelopes, `watch`/`failsafe`, UDP/IPC, and `infal_embed` C ABI). Requirements (`需求`/`req`), least-privilege policies (`底线`/`policy`), critical rules, tests (`测试`/`test`), and property fuzzing (`性质`/`property`) are first-class language constructs.
> - **Full-Sentence Controlled Natural Language (`.infal`, `zh`/`en`/`ja`/`es`)**: Readable by humans without memorizing symbol-heavy syntax and engineered for high LLM accuracy (`infal primer --core --lang en|zh|ja|es`), backed by **10 composable pure-`.infal` official kits** ([`packages/`](packages/README.md)). Files declaring a `程序：...` / `套件：...` / `program: ...` header use **zero-`#` Full-Sentence CNL** (parsed 100% deterministically in pure Rust with zero bundled LLM while rejecting unmarked free prose fail-closed; see [`examples/10-full-sentence-cnl/`](examples/10-full-sentence-cnl/README.md)).
> - **Optional Legacy Python Migration Bridge (`.py -> SafeIR`)**: For teams incrementally migrating existing Python rules, Infal also provides a secondary fail-closed Python 3 strict-subset bridge (`infal new --lang py`, [`examples/09-python-strict-subset/`](examples/09-python-strict-subset/README.md)) that compiles onto the same `SafeIR` prover, taint firewall, JIT, Vault, and Studio. *(Legacy v2 orthogonal syntax is retained solely for internal compatibility tests and is rejected by default in the CLI.)*
> *(Honest boundary: Infal is focused on application logic and safe higher-level/device control — it does not aim to replace bare-metal OS kernels / hard-RTOS interrupt drivers or run arbitrary unmanaged third-party CPython/npm packages directly; external ecosystems connect through MCP, `infal caps wrap-py`/`wrap-node`, Wasm plugins, or `infal_embed`.)*

```infal
// Full-Sentence Controlled Natural Language (v0.60.0 — zero #, zero dotted stdlib APIs, zero bundled LLM)
套件：设备与机器人安全控制套件
底线：最大步数 200000

定义方法 封装协议帧，纯函数，接收（指令号 为 整数，载荷值 为 整数），返回 字节
  前置：指令号 至少 0 且 指令号 至多 65535 且 载荷值 至少 0 且 载荷值 至多 4294967295，说明 "指令号为 u16 且载荷为 u32"
  设 帧头 为 列表转字节([170, 85])
  设 主体 为 拼接字节(拼接字节(帧头, 编码大端16位整数(指令号)), 编码大端32位整数(载荷值))
  设 校验值 为 计算CRC32校验(主体)
  返回 拼接字节(主体, 编码大端32位整数(校验值))
```

<p align="center">
  <img src="docs/assets/infal-vs-python-demo.gif" alt="Infal v0.57.1 vs Python 3.14 Live Blind Run (deepseek-chat)" width="100%">
</p>

Under the hood, `.infal` uses **Multilingual Controlled Natural Language** (`en` `#fn`/`#let`, `zh` `#方法`/`#令`, `ja` `#関数`/`#定数`, `es` `#funcion`/`#sea`) — human-auditable in seconds and quality-optimized for LLMs (`infal primer --core --lang en|zh|ja|es`) — backed by a **deterministic `#req` verifier**, **Project Goal Constitution + 6-class Anti-Drift Auditor (`infal goal`)**, **V2.1 Static `L0`/`L1`/`L2` Risk Floor + Collaborative Clarification Ledger + `AUTONOMOUS`/`SUPERVISED` Dual-Mode Gate (`infal clarify`)**, **Zero-Code Human Delivery Console (`infal studio`)**, **PII-Safe Live Traffic Recording (`infal serve --record-traffic`) + Shadow Traffic Replay (`infal shadow`) + Ed25519 Signed Auto-Rollback Vault (`infal vault`)**, an **MIT open-source compiler-independent TCB Verifier ([`verifier/`](verifier/README.md), ~950-LOC `proof.rs` core / ~4k-LOC standalone crate, `15/15` red-team attacks & `10,000/10,000` fuzzer mutations rejected in `0.57s`)**, **sandboxed pure-Rust WebAssembly plugins (`wasm.call`, `47.8 µs/call`)**, **1-command Python/Node wrapping (`infal caps wrap-py`/`wrap-node`) + Vault/JIT-enabled `infal_embed`**, and **27 built-in MCP tools** ([`mcp/server.json`](mcp/server.json)).

---

## Four-Layer Responsibility & Contract-Based QA Boundary

To keep architecture reviews and external QA evaluations objective and unambiguous, Infal separates guarantees across four independent layers:

| Layer | Location | Guaranteed by This Layer (Defects Count Here) | Explicitly Out of Scope (Upper-Layer / Caller Responsibility) |
|---|---|---|---|
| **1. Language Kernel & TCB** | `infal` binary (`pons-core`) + [`verifier/`](verifier/README.md) | Static types, algebraic effects, taint non-interference, exact declared resource budgets (`max_steps`, `max_memory_bytes`, `max_handles`), Ed25519 + 12/12 MIT TCB, VM/JIT parity, explicit SQLite transaction atomicity | Application business logic correctness, caller algorithm complexity ($O(N^2)$ hitting declared budgets), or omitted transactions |
| **2. Infal Studio** | `infal studio` | Strict consistency across Human Approval -> Signed Record -> Generated `.infal` -> Execution Result, stale-proposal & conflict rejection, invalid parameter blocking | Domain-specific numeric policy choices (financial limits, physical tolerances) |
| **3. General Runtime Harness** | [`infal-harness`](https://github.com/unfalltable/infal-harness) (`CONTRACT.md`) | Domain-neutral structured `DecisionGate`, strict `RuntimeSignal` (up to 256 tokens, multiset & cross-epoch continuity), atomic concurrent audit chain + paginated verification, lossless anti-hardcoding skill audit & 4-tier bounded memory | Natural-language disambiguation, domain safety rules, hardware protocol decoding, physical post-grasp verification |
| **4. Reference Demo Applications** | [`examples/`](examples/) (e.g., [Demo 13](examples/13-voice-ai-robot-brain/README.md)) | End-to-end reference integrations demonstrating how callers wire constitutions and hardware/business adapters | **Not a proxy for kernel or harness guarantees**; production deployments must customize domain constitutions and closed-loop sensor checks for their target hardware |

---

## Visual Architecture & AI-to-Production Delivery Loop

<p align="center">
  <img src="docs/assets/v060-architecture-en.png" alt="Infal v0.60.0 4-Layer Architecture and Verifiable Delivery Gate" width="100%">
</p>

```mermaid
flowchart LR
  A["AI writes .infal<br/>(or .py bridge)"] --> B["Compile-Time Gate<br/>infal check · test · mutate"]
  B --> C["Risk & Shadow Gate<br/>L0/L1/L2 clarify · shadow"]
  C --> D["MIT 943-LOC TCB<br/>12 Invariants + Ed25519"]
  D --> E["infal serve --vault<br/>M:N Fibers · OS Netpoller"]
  E -->|"60s Sliding Trap / PII"| F["ms Auto-Rollback<br/>+ auto_regression.infal"]
  F -.->|"Feedback to AI"| A
```

---

## Why a New Language for the AI Era? Five Real Post-Green Failures Infal Prevents

When an LLM writes and maintains code autonomously, syntax errors are rarely the real danger. The dangerous failures happen **after ordinary tests turn green**:

| Real AI-Coding Failure | What Usually Happens | What Infal Does Built-In (`v0.57.0`) |
|---|---|---|
| **1. Subtle cross-module math, struct/list & side-effect bugs** | Existing unit tests pass, yet a cross-module formula or struct field calculation is wrong, a duplicate-write path still fires `net.post`, or error paths are never tested. | Write one-line `#req` rules directly in `.infal` (`#req meter.convert: returns (reading - offset) * scale`, `#req call db.exec exactly 1 times`, `#req in duplicate forbid net.post`). The compiler derives contracts over **scalars, lists, maps, and single/multi-line `#struct` types**, probes with **Cranelift JIT acceleration** (e.g., `768/768 EXHAUSTIVELY_PROVED` on `256×256` grids in `4.13s`), verifies DB/HTTP counts/order, and enforces external failure coverage via `--require-checks external_failure_coverage` — **offline with `--no-ai`**. |
| **2. Self-deceiving weak tests** | AI writes buggy fee logic (`* 3` instead of `* 2`), tests only `0` and `1` items, sees `100% passed`, and declares victory. | `infal progress` & `infal review` run module-qualified, diff-focused **multi-core parallel AST mutation adequacy checks** (default 96 mutants, **3.31×** faster) and degenerate-input detection — blocking delivery (`BLOCKED`, `WEAK`, `80%`) with exact surviving mutants. |
| **3. "Fix A, break deep downstream B" or silent test weakening** | AI edits a shared library and breaks an app nested 5 directories deep, or weakens an assertion to make CI green. | `infal verify-patch` supports **atomic multi-file `{ "patches": [...] }` transactions**, auto-discovers upstream importers up to **32 levels deep**, blocks assertion weakening, replays Ed25519-signed frozen acceptance locks, and rolls back atomically before touching disk. |
| **4. Unsafe external tool / MCP integration** | AI glues external MCP responses straight into SQL queries, hangs on stalled servers, or breaks offline CI builds. | Native **Local `stdio` + Remote Streamable HTTP/SSE (`mcp-http-v1`, pure-Rust TLS 1.3)** MCP Client Bridge (`infal.mcp.json`) enforces `#policy: allow_domain`, `${ENV_VAR}` header expansion with zero secret logging, per-call timeouts, mandatory `TAINT_UNTRUSTED` taint floor (**compile-time `TAINT_LEAK` + runtime `PLUGIN_TAINT_BLOCK`**), and **`infal caps lock`** -> secret-free SHA-256 `infal.mcp.lock.json` for zero-subprocess offline/CI verification. |
| **5. Requirement drift, opaque progress & endless "almost done" loops** | Over multi-turn sessions, AI quietly mutates original requirements, adds unrequested features, breaks already-finished goals, or gives vague "90% done" status reports without showing real runnable outcomes. | **`infal goal`** locks human-approved requirements in a signed Goal Constitution (`infal.goals.json` + Ed25519/SHA-256 `infal.goals.lock.json`), reports exact discrete per-goal states (`NOT_STARTED` / `IN_PROGRESS` / `SELF_TEST_ONLY` / `REGRESSED` / `VERIFIED`) with `X / N` progress & `remainingWork[]`, audits **6 classes of AI drift** (`GOAL_DELETED_OR_TAMPERED`, `GOAL_BINDING_WEAKENED`, `UNBOUND_SCOPE_CREEP_EXPORT`, `UNTRACKED_CODE_CHURN`, `OUT_OF_SCOPE_VIOLATION`, `GOAL_REGRESSION`), and executes real `showcaseCalls` live in InfalVM to output a **Human Outcome Showcase** + hard stop gate (`COMPLETE_READY_TO_STOP` / `INCOMPLETE` / `DRIFT_BLOCKED`). |

---

## What's New in `v0.60.0`: Full-Sentence Natural Language, M:N Virtual Threads, OS Netpoller, Robotics RT & Production Ops

<p align="center">
  <img src="docs/assets/v060-safety-robotics-en.png" alt="Infal v0.60.0 AI Safety Governance, Chaos Hardening and Robotics Real-Time Control" width="100%">
</p>

- **Zero-`#` Full-Sentence Controlled Natural Language, Typed `Map<i64/bool, V>`, 10 Unified Kits & Two Flagship Showcases**: Opt-in module headers (`程序：...` / `套件：...` / `program: ...`) unlock fluent full-sentence syntax (including spaced `否则 如果 ... 则` / `else if ...` with fail-closed trailing-content checks on `else`), typed non-string maps (`Map<i64, V>` / `字典<整数, V>`, `Map<bool, V>` / `字典<布尔, V>` with numeric/boolean sorted `keys`/`values`/`entries` & typed `for k in m` iteration), and ~65 single-source-of-truth Chinese stdlib/capability verbs with zero bundled local LLM and fail-closed unmarked-prose rejection — verified across all **10 official kits** (`web_kit`, `data_kit`, `agent_kit`, `auth_kit`, `ledger_kit`, `webhook_kit`, `schedule_kit`, `obs_kit`, `control_kit`, `robotics_bus_kit`), **Demo 10 (`examples/10-full-sentence-cnl/`)**, **Flagship #1 Demo 11 (`examples/11-opc-order-and-control-hub/`, `PROVED`, `27/27` tests)**, and **Flagship #2 Demo 12 (`examples/12-robotics-closed-loop-sim/`, `PROVED`, `14/14` tests + live 50 Hz UDP rigid-body/thermal physics simulator)**.
- **Production Ops, REST/Observability & Storage Hardening (`infal-serve` + `infal-std` + `infal-cap-store`)**:
  - **Full REST + W3C Trace Context + Pure-Rust Gzip + Graceful Drain (`infal-serve`)**: Supports `GET`/`POST`/`PUT`/`PATCH`/`DELETE`/`OPTIONS` with REST path-ID routing (`/api/<fn>/<id>` bound cleanly to the first typed export parameter), W3C `traceparent` parsing & child `spanId` propagation across HTTP headers and JSON `--access-log`, automatic RFC 1952 Gzip compression (`Accept-Encoding: gzip` for bodies `>= 1024 B`, pure-Rust `miniz_oxide`), isolated `--sandbox`/`--data` storage across both direct `.infal` and `--vault` modes, immediate idle Keep-Alive wake-up on `SIGTERM`/`SIGINT` (`--drain-timeout`, `--host`, `--workers`, `--web`), Kubernetes-style `/readyz` / `/_infal/ready` (`503` while draining), and Prometheus `/metrics` gauges (`infal_http_in_flight_requests`, `infal_http_draining`, `infal_process_uptime_seconds`).
  - **Hardened DB Pools & SQLite WAL `std.tx`**: PostgreSQL, MySQL & Redis pools run health probes outside the global pool mutex with 60 s idle TTL, 600 s max lifetime, global 64-idle cap, and dead-socket eviction + redial; `std.tx` persistent idempotency ledgers and `cap-sqlite` use bounded `512 KB` page caches (`mmap_size=0`, `wal_autocheckpoint=200`, `journal_size_limit=4MB`, **O(1) B-tree indexed SQLite WAL**, `2,000 keys / 4,000 atomic writes` in `443 ms`, `0 ms` replay, full backward compatibility for legacy `.json` ledgers & `infal tx audit`).
- **Colorless M:N Virtual Threads (`VmFiber`) & 100% Event-Driven Network/DB Client OS Netpoller (`epoll` / `kqueue` / `WSAPoll`)**:
  - `task.spawn` multiplexes lightweight user-space virtual threads (~2–5 KB each, 512-step preemptive quantum, zero `async`/`await` coloring) onto a shared lazy `FiberScheduler::global()` pool (`M = CPU cores, 2..=16` OS carrier threads, 0 per-request OS thread churn) with non-blocking `chan.*` / `chan.select` / `time.sleep_ms` / `task.join` / nested scope teardown — measured at **10,000 concurrent virtual threads in `143 ms`** and **2,000 concurrent 40 ms sleeps in `82 ms`**.
  - Dedicated OS Netpoller (`mio 1.0.3` `epoll`/`kqueue` on Linux/macOS, native `WSAPoll` on Windows) now covers the **entire inbound & outbound network + database client stack**: inbound TCP/UDP/WS/HTTP (`net.accept`/`net.read`/`net.write`/`net.poll`/`net.udp_recv`/`net.ws_recv`/`net.http_read_request`) AND non-blocking outbound **TCP, HTTP, TLS 1.3/1.2 (`rustls` sans-I/O `net.tls_connect` + IP/`localhost` `https://`), `redis.*` RESP2/RESP3 (`redis://` + `rediss://`), `pg.*` PostgreSQL v3.0 (plain + TLS 1.3 + MD5/SCRAM-SHA-256), and `mysql.*` MySQL/MariaDB v10 (text + binary prepared statements)** at **0 carrier & 0 `BlockingPool` threads** — verified at **1,001 simultaneous live TCP socket fibers (`1,718 ms`)**, **160 barrier-held outbound `net.get` fibers (`90 ms`)**, **128 barrier-held TLS 1.3 handshakes (`0.60 s`)**, **128 barrier-held `redis.*` RESP3 fibers (`0.10 s`)**, **128 barrier-held `pg.*` v3.0 fibers (`0.07 s`)**, and **128 barrier-held `mysql.*` v10 binary fibers (`0.19 s`, all 2× beyond the 64-thread `BlockingPool`)**. Tuned Flagship #1 **60 s 24-concurrency release soak (`16.88 MB` release binary)** sustained **`111,777` requests (`1,858.6 req/s`, `P50 = 9.09 ms`, `P95 = 20.53 ms`, `P99 = 48.61 ms`, `213,504` M:N virtual threads, `0` errors, flat steady-state RSS plateau `44–46 MB` / `46.41 MB` final, handles `187 -> 178`, `17.3 ms` graceful drain)**.
- **Deepened Robotics Real-Time Control & Flagship #2 Live 50 Hz Physics Simulator**:
  - Non-blocking coarse sleep + precision microsecond spin inside virtual-thread `rt.wait_period` (**200 Hz loop measured at `1 µs` avg / `38 µs` max jitter, `0` overruns**; live 50 Hz UDP closed-loop robot joint simulator in [`examples/12-robotics-closed-loop-sim/`](examples/12-robotics-closed-loop-sim/README.md) verified on the release binary at **`189/189` IEEE CRC-32 frames, `0` CRC errors, `0` deadline overruns, `15 µs` avg / `1,895 µs` max jitter on non-RTOS Windows**, tracking `0° -> 91.15°` and smoothly ramping torque to `0` on injected 95°C thermal runaway & sensor heartbeat freeze, with interactive HTML5 Canvas visualizer).
  - Built-in `rt.stats()` (`实时统计`) telemetry + fatal uncatchable **`rt.max_overruns(n)` (`RT_DEADLINE_OVERRUN`)** automatically triggering bounded `故障兜底`/`failsafe` E-stop, real sleep-overshoot overrun counting, plus formally verified `一阶低通滤波`, `安全急停衰减`, and `校验心跳新鲜度` primitives in `control_kit`.
- **Adversarial Chaos Campaign (`10` Real Bugs Fixed), Checked-Overflow Constitution, MySQL 8 RSA-OAEP/TLS 1.3 & Deep Verification**:
  - **Opt-In Checked Overflow Constitution (`底线：禁止整数溢出` / `#policy: checked_overflow`)**: Disables silent `i64` wraparound across constant folding and VM execution (`ARITHMETIC_OVERFLOW`), enabled on Flagships #1 & #2 (immediately surfacing and fixing 3 real contract-solved overflow bugs in `billing_domain.infal`, `control_kit`, and `data_kit`).
  - **10 Real Chaos Bugs Fixed & Regression-Locked**: Concurrent SQLite refund double-spend (`BEGIN IMMEDIATE` + atomic conditional `UPDATE`); multi-fiber cooperative `db.begin` parking, transaction owner isolation (`DB_TX_BUSY_BY_FIBER`/`DB_TX_NOT_OWNED`), and dying-fiber automatic rollback; strict HTTP `Content-Length`/chunked/TCP-RST/8 MiB framing; RFC 6455 fragmented WebSocket + interleaved Ping reassembly; 60 s sliding-window `--rollback-on-errors` + zero-dep embedded PII/secret response scanner; fail-closed orphan/duplicate `否则` branch rejection; **MySQL 8 `caching_sha2_password` Full Auth RSA-OAEP-SHA1 (non-TLS `0x04 -> 0x02 -> PEM -> OAEP-SHA1`) + native `SSLRequest` TLS 1.3 upgrade (`mysqls://` / `?sslmode=require`)**; and real `rt.wait_period` sleep-overshoot overrun tracking.
  - **Live Bare-Linux `x86_64` Docker DB, 3-DB Crash Failover, 12/12 Demos, 24-Hour Continuous Soak & `infal_embed` C ABI Verification (Ubuntu 24.04 & Windows `x86_64`)**: Verified live over Linux `epoll` OS Netpoller against real Docker engines — **MySQL `8.4.13`** (cold `caching_sha2_password` Full Auth RSA-OAEP-SHA1 + `tx_rollback`/`tx_commit` + `pooled=true` + `REQUIRE SSL` rejection & `SSLRequest` TLS 1.3 + `72` concurrent TLS M:N virtual threads `72/72` rows in `1,485 ms`), **MariaDB `11.8.10`** (binary prepared statements + `pooled=true`), **PostgreSQL `16.15`** (SCRAM-SHA-256 plain + TLS 1.3 + `tx_rollback`/`tx_commit` + `pooled=true` + `72` concurrent TLS M:N virtual threads `72/72` rows in `671 ms`), and **Redis `7`** (AUTH + plain/TLS 1.3 + `pooled=true` + `72` concurrent TLS M:N virtual threads `counter=72` in `107 ms`), plus uncatchable `MYSQL_TABLE_DENIED` / `PG_TABLE_DENIED` / `REDIS_KEY_PREFIX_DENIED` firewall traps; **live 3-DB mid-flight crash-restart failover** (`docker restart -t 1` killing PostgreSQL 16 + MariaDB 11 + Redis 7 under active `infal serve` pools -> outside-mutex dead-socket eviction, transparent redial `pooled=False/False/False`, `HTTP 200 OK` exact data in **`227.2 ms`**, `0` crashes, immediate re-pooling `True/True/True`); **12/12 demos & 10/10 kits passed in `12 s`**; Flagship #1 **30 s 24-concurrency Linux soak passed `36,906` reqs (`1,222.9 req/s`, `P50 = 15.05 ms`, `P95 = 40.95 ms`, `71,264` fibers, `0` errors, FDs `74 -> 50`, `32.8 ms` drain)**; **24-hour (`86,400.62 s`) continuous Ubuntu 24.04 dual-workload live soak ([`docs/SOAK_24H_UBUNTU_REPORT.md`](docs/SOAK_24H_UBUNTU_REPORT.md)) completed with `4,711,516` real requests and `0` errors** (OPC Hub `2,844,788` reqs / `6,806,752` M:N fibers / `709,032` idempotent dedupes / `568,049` over-refunds blocked / median `P95 = 4.02 ms` / flat RSS `57.44 MB` / flat FD `36` / `32.1 ms` drain + PG16/Redis7 dual-DB `1,866,728` reqs / `100.0%` pool hit / median `P95 = 6.12 ms` / flat RSS `15.71 MB` / flat FD `26` / `15.8 ms` drain); and **`v0.60.0` `infal_embed` C ABI shared libraries** (`14.58 MB` Windows `.dll` & `12.03 MB` Linux `.so`) verified end-to-end via Python `ctypes` SDK (`sdks/python/infal_embed.py`) including `checked_overflow` runtime traps (`VM_TRAPPED`).
  - **Deep SIL, JIT Fuzz, Clean-Room CLI & Blind External AI Builder Verification**: Verified **2-DOF nonlinear RK4 arm SIL** at 50 Hz (`88.65°` target `90°`, 92°C E-stop, `0` bad CRC / `0` OOB torque), **100 Hz jitter under 6-thread CPU + disk burn** (`P50 = 0 µs`, `P95 = 0 µs`, `P99 = 43 µs`, `Max = 1,657 µs`, `avg = 4 µs`), **150-program × 25-call (`3,750` runs) Cranelift JIT vs `--no-jit` differential fuzz** (`0` divergences in `2.33 s`), `std.decimal` 128-bit torture (`6/6` + PII taint), stripped-PATH zero-Rust clean-room CLI smoke, `infal lsp` 10-file + 30 malformed `didChange` fuzz (`P95 = 2.7 ms`, `0` crashes), and an isolated **Blind External AI Builder** trial producing a 4-file multi-module Ticket/Decimal/SQLite/Webhook service (`0` turn-1 compile errors, `5/5` tests, `95.8%` mutation score, live HTTP 200 OK) — whose friction report directly drove CNL-first `infal spec --ebnf`, transitive `infal doc`, `infal fmt` tab/blank-line normalization, and static HTTP-export taint warnings (`EXPORT_UNTRUSTED_CONTROL_FLOW_WARNING` / `EXPORT_UNTRUSTED_SINK_WARNING`) in `infal check`.

## Earlier Milestone: `v0.59.0` (Optional Legacy Python 3 Strict-Subset Migration Bridge)

- **Optional Legacy Python 3 Migration Bridge (`.py -> SafeIR`)**: For teams incrementally migrating existing Python rules onto Infal without an immediate rewrite, a pure-Rust strict subset compiles type-annotated Python 3 (`@dataclass`, `Enum`, `Protocol`, `policy(...)`, `@requires`/`@ensures`, `Sensitive[str]`, comprehensions, `match/case`, `try/except`, `with defer():`, `def test_*`, `@property`) directly into Infal's canonical `SafeIR` & `.ibc` bytecode, cross-importable with `.infal`.
- **Fail-Closed Dynamic Python Rejection (`PY_SUBSET_REJECTED`)**: Statically rejects `eval`/`exec`/`compile`/`getattr`/`open`/`import os`/`requests`/`subprocess`/`socket`/`sqlite3`/`ctypes`/`pickle`/`global`/`yield`/`async`/`*args`/`**kwargs`/`sorted(..., key=...)` at compile time.
- **Migration Ergonomics & Full Gate Parity**: `infal primer --lang py`, `infal new <dir> --lang py`, indentation-safe `infal fmt`, native Cranelift JIT, and **Demo 9 (`examples/09-python-strict-subset/`)**.

## Earlier Milestone: `v0.58.0` (Production Safety Vault, Live Traffic Loop, Zero-Code Studio & Open-Source TCB)

<p align="center">
  <img src="docs/assets/studio-01-blocked-en.png" alt="Infal Studio Zero-Code Safety Gate & L2 Sign-Off" width="100%">
</p>
<p align="center">
  <img src="docs/assets/studio-03-shadow-rollback-en.png" alt="Infal Studio Shadow Traffic Diff & Millisecond Auto-Rollback" width="100%">
</p>

> Full 4-card gallery (`1270×760`): [01 Safety Gate & L2 Sign-Off](docs/assets/studio-01-blocked-en.png) · [02 Live Tryout & Safety Promises](docs/assets/studio-02-tryout-promises-en.png) · [03 Shadow Replay & Auto-Rollback](docs/assets/studio-03-shadow-rollback-en.png) · [04 943-LOC MIT TCB & Benchmarks](docs/assets/studio-04-tcb-benchmarks-en.png)

- **Zero-Code Non-Programmer Delivery Console (`infal studio`, zero-Node single-binary)**: Run `infal studio <entry.infal> --port 4330` to open a built-in bilingual (EN/ZH) sign-off console (`127.0.0.1`, CSRF-protected). Without reading source code, business owners see a clear `READY_TO_SHIP / BLOCKED` gate, **`12/12` Minimal TCB Audit Badge**, **Plain-Language `#policy` Safety Promises**, **1-click L2 Business Decision Sign-Off**, an **Interactive Live Outcome Tryout** sandbox, **auto-discovered live-traffic Shadow Diff**, auto-generated `auto_regression.infal` previews, and **1-click Ed25519 Sign & Ship Live / Instant Rollback** (raw `.infal` files stay tucked in an optional collapsed audit drawer).
- **PII-Safe Live Traffic Recording (`--record-traffic`) & Zero-Side-Effect Shadow Replay (`infal shadow`)**: `infal serve --vault .infal-vault --record-traffic` captures real production `/api/*` requests as bounded JSONL fixtures while **strictly skipping any sensitive-param, PII/SECRET-tainted, or secret-pattern request**; `infal shadow` and `infal studio` automatically replay those real traces simultaneously through active signed bytecode and AI's new candidate (`SHADOW_SAFE_TO_PROMOTE` vs `SHADOW_DIFF_BLOCKED`) and export divergent cases as executable `#test` regressions.
- **Ed25519 Signed Production Vault & Automatic Circuit-Breaker Rollback (`infal vault` + `infal serve --vault`)**: `infal vault stage` enforces 5 sequential production gates (compile/0 stubs + 100% specs + 0 unconfirmed L2 + shadow diff + Ed25519 signing); `infal serve --vault <dir> --rollback-on-errors 3` supports zero-downtime hot-swap (`POST /_infal/vault/reload`) and automatically rolls live traffic back to the previous verified signed revision in milliseconds on consecutive runtime traps or PII taint blocks — auto-generating `auto_regression.infal` from the live failure!
- **MIT Open-Source 943-LOC Minimal Auditable TCB Verifier ([`verifier/`](verifier/README.md))**: Don't trust AI — and don't even trust our compiler! The exact 12-invariant compiler-independent bytecode admission verifier (`ed25519-dalek` + `getrandom` only; strict allowlist `TCB-12` covering direct calls, closures, `CallIndirect`, and `CallMethod`) + standalone `infal-verify` CLI + `15/15` red-team & `10,000`-iteration fuzzer is now **MIT open-source** right in this repo (`cd verifier && cargo test --release`).
- **Production Vault + Cranelift JIT in `infal_embed` & Official MCP Manifest**: `infal_embed` C ABI + Python/Node/C SDKs now support `load_pbc`, `load_vault`, zero-restart `reload_vault`, and `audit_tcb` with 12-invariant TCB enforcement and precompiled Cranelift JIT; added 27-tool [`mcp/server.json`](mcp/server.json) + runnable **Demo 8 (`examples/08-production-vault-and-studio/`)** (`run-demos.py` **8/8** passing).

## Earlier Milestone: `v0.57.0` (V2.1 — Collaborative Clarification & Dual-Mode Gate)

- **Static Objective `L0` / `L1` / `L2` Risk Floor (`effects.rs`)**: Compiler transitively analyzes the call graph to classify every function into `L0` (pure/read-only), `L1` (reversible local state), or `L2` (irreversible/SQL/network/FFI/Wasm/hardware writes, sensitive sinks, locked `#req`, or 4-language `critical` / `关键规则` qualifier). Host LLMs may escalate risk upward, but any downgrade attempt is hard-rejected (`RISK_DOWNGRADE_REJECTED`).
- **Host-LLM Collaborative Assumption Ledger (`infal.assumptions.v2`) with Zero Bundled Local LLM**: Added **3 draft-only MCP tools** (`infal_clarify_scan`, `infal_clarify_propose`, `infal_clarify_status` — expanding the built-in MCP server to **25 tools**) plus pure-AST static clue scanning (unexplained boundary thresholds on L2/exported functions & multi-write functions lacking tx/idempotency). Draft vs. confirmation authority is strictly isolated: MCP tools hard-reject `HUMAN_CONFIRMED` / `decidedBy="HUMAN"` (`PERMISSION_DENIED`); only human-side CLI (`infal clarify confirm [--option ...] [--sign-key ...]`) can confirm or override with optional Ed25519 signing and live offline VM `exampleCases` verification.
- **`AUTONOMOUS` vs. `SUPERVISED` Dual-Mode Gate (`infal.mod.json` / `--mode`)**:
  - **`SUPERVISED` (default)**: Surfaces ONLY unconfirmed `L2` items at the top of `infal review` / `infal goal status`, collapses `L1` defaults, and keeps `L0` silent; editing a confirmed function body invalidates its hash (`STALE_L2_ASSUMPTION`) and human overrides trigger rework (`ASSUMPTION_OVERRIDDEN` + `ASSUMPTION_EXAMPLE_MISMATCH`).
  - **`AUTONOMOUS` (robots & unattended agents)**: Runs in-policy `L0`/`L1`/`L2` (`BRAIN_AUTO`) with **zero human stalls**, while continuing to hard-block any `#policy` / capability / taint breach (`mode` in `.lock.json` is never trusted for privilege escalation).
- **New Runnable Public Showcase**: Added **Demo 7 (`examples/07-v21-collaborative-clarification/`)** exercising live `infal mcp` stdio JSON-RPC + CLI `infal clarify review/confirm` across both supervised refund delivery and autonomous greenhouse patrol robot modes (`run-demos.py` **7/7** passing).

## Earlier Milestone: `v0.56.0` (V2.0)

- **In-Process Sandboxed WebAssembly Plugins (`infal-cap-wasm`, pure-Rust `wasmi`)**: `#policy: allow_wasm` / `#底线：允许组件`, SHA-256 `infal.wasm.json`, fuel + linear memory limits, scalar & JSON ABI, and mandatory `[UNTRUSTED]` taint floor (`47.8 µs/call` verified on bare Linux `x86_64`, Windows `x86_64`, and Linux `ARM64`).
- **Smooth Polyglot Bridge & Reverse Host Embedding**: `infal caps wrap-py` / `wrap-node` / `add` 1-command wrapping into `infal.mcp.json` (new **Demo 6: `examples/06-polyglot-eco-bridge/`**), plus **`infal_embed` C ABI shared library** (`.dll`/`.so`) with zero-dependency C / Python (`ctypes`) / Node bindings enforcing `#policy` and PII firewalls in-process.
- **Production Pooled PostgreSQL, MySQL/MariaDB & Redis Drivers**: Pure-Rust `pg.*` (SCRAM-SHA-256), `mysql.*` (v10 binary prepared statements), and `redis.*` with idle connection pooling (`pooled=true`), `#policy: allow_table` / `#policy: allow_redis_prefix`, DDL ban, and SQL taint firewall — verified live against Docker `postgres:16-alpine`, `mariadb:11`, and `redis:7-alpine`.
- **Native RFC 6455 WebSocket Server & 5-Minute Endurance**: `/ws/<fn>` full-duplex upgrade (`ws://`/`wss://`) with Bearer auth, Ping→Pong, and PII `TAINT_VIOLATION` blocking; bare-Linux **5-minute (`300s`) concurrent HTTP + SQLite + WebSocket soak** passed **`141,032` ops with `0` errors** (write P50 `0.88 ms`, P95 `2.49 ms`, 100% SQLite consistency; 40s fixed-table control probe at `1,622 ops/s` confirmed flat `RssAnon` `4.66 → 5.24 MB`, zero heap leak).
- **Columnar Record-List Cranelift JIT (`7.02×` faster `orders_8k`) & L1 Pre-Parse Bytecode Cache**: `orders_8k` dropped from `3.631 ms` (`v0.55.0`) to **`0.517 ms` 9-run median** (min **`0.468 ms`**, bit-exact `--no-jit` parity); `.infal-cache/fast/` pre-parse SHA-256 manifest cuts warm 200-fn startup `96.15 ms → 57.40 ms` (`1.68×`).
- **VS Code Extension, Upgraded LSP, Cross-Module `infal pkg` Lock & 4-Platform CI**: Zero-dependency `editors/vscode-infal/` (EN/ZH/JA/ES highlighting + `infal lsp`), stdlib/capability hover & 1-hunk `repairPatch` CodeActions, `infal pkg add/install/lock` recursive SHA-256 lock (`LOCK_SHA256_MISMATCH`), and PyYAML-validated `.github/workflows/release.yml` (`windows-latest`, `ubuntu-latest`, `ubuntu-24.04-arm`, `macos-14`).

## Earlier Highlights (`v0.54.0` – `v0.55.0` — V1.0 Milestone)

- **Project Goal Constitution, 6-Class Anti-Drift Auditor & Live Human Outcome Showcase (`v0.55.0`)**:
  - Added `infal goal init`, `infal goal lock`, `infal goal status`, `infal goal drift`, and `infal goal showcase` (`--md` / `--html` / `--json`), plus **3 new native MCP tools** (`infal_goal_status`, `infal_goal_drift`, `infal_goal_showcase` — expanding the built-in MCP server to **22 tools**).
  - Implemented zero-drift `adt.unwrap(opt_or_res)` across IR/typechecker/codegen/VM and removed the misleading `#policy: max_steps 500000` line from Golden Primer examples.
  - Added runnable public showcase **`examples/05-goal-drift-and-progress/`** (`run-demos.py` **5/5** passing).
- **Quality-First Multilingual Primers & Zero-Friction Auto-Repair (`v0.54.0`)**:
  - Rebuilt 4-language (`en`/`zh`/`ja`/`es`) Golden Primers with copy-pasteable end-to-end recipes and anti-pitfall tables; fixed `#end`/`#file:`/`#：` to emit immediate 1-hunk `repairPatch` instead of ambiguous `NEEDS_CLARIFICATION`; tolerated trailing `:` on control-flow headers and redundant `./std` imports.
  - Live `v0.54.0` `InfalBench v2.0` rebounded paired Pass@1 from `0%–22%` (`v0.53`) to **`60%–88.9%`** (`Doubao infal-nl 88.9% Pass@1 / 100% Final / 56,966 total tokens`, `GLM infal-en 91.7% Final / 90.9% 3-Turn Evolution`, **`0.0%` silent defects**, **`100%` capability-probe blocking**).
- **FastVM Superinstructions + Monomorphic IC, Widened Cranelift JIT & SQLite Endurance (`v0.50.0` – `v0.53.0`)**:
  - Unified pure 4-language Controlled Natural Language (`#trait`/`#impl`, `#watch`/`#failsafe`/`#policy: envelope`), sped up dynamic `orders_8k` **`1.89×`** (`3.40–3.49 ms`), hit **9/9 (`100%`)** AI-style `jobs_32k` JIT eligibility (`0.15 ms` kernel = `125.9×` vs FastVM), and verified 90-second concurrent `infal serve` + SQLite endurance (**110,132 reqs, 0 errors, `1,221.4 req/s`**).

---

## 30-Second Quickstart (Zero Toolchain Dependencies)

1. Download precompiled single-file binaries from **[`v0.60.0` Pre-release (Windows & Linux `x86_64`)](https://github.com/unfalltable/infal/releases/tag/v0.60.0)** or **[`v0.59.0` Latest (all 4 platforms incl. macOS `arm64` & Linux `arm64`)](https://github.com/unfalltable/infal/releases/latest)** *(native `v0.60.0` `macos-arm64` & `linux-arm64` builds will be attached to `v0.60.0` before promoting it to `Latest`)*:
   - **Windows `x86_64`** (`v0.60.0`): `infal-v0.60.0-windows-x86_64.exe` + `infal_embed-v0.60.0-windows-x86_64.dll`
   - **Linux `x86_64`** (`v0.60.0`): `infal-v0.60.0-linux-x86_64` + `libinfal_embed-v0.60.0-linux-x86_64.so`
   - **macOS Apple Silicon (`arm64`) / Linux `ARM64`** (`v0.59.0` Latest): `infal-v0.59.0-<platform>` + `libinfal_embed-v0.59.0-<platform>`
   - Checksums: `SHA256SUMS.txt` *(or audit the MIT open-source TCB verifier directly from source via `cd verifier && cargo test --locked --release`)*
2. Verify the binary and run all **12 live showcase demos** *(`v0.60.0` runs all 12/12 in ~11–12 s including Full-Sentence CNL, 10 official kits, Flagship #1 Hub & Flagship #2 50 Hz Robotics Simulator; `v0.59.0` runs Demos 1–9)*:

```bash
infal --version
infal primer --core --lang en   # Primary language: 4-language Controlled Natural Language Primer (en|zh|ja|es)
infal new my-app                # Scaffold a verified .infal project
python scripts/run-demos.py --infal /path/to/infal
```

You will see twelve live demonstrations execute end-to-end on your machine:
1. **`examples/01-nl-requirement-guard`** — One-line `#req` / `#需求` declarations (includes runnable English `main_en.infal` and Chinese `main.infal`) verify a 3-parameter cross-module formula and DB/HTTP call order/count rules; on `main_buggy.infal`, `infal check --no-ai` catches **both** the cross-module math counterexample and the forbidden duplicate `net.post` call in one pass.
2. **`examples/02-anti-weak-test`** — A buggy `.infal` billing function whose own unit test passes `100%`, yet `infal progress` & `infal review` catch the weak test and block delivery (`BLOCKED`, `80%`, `WEAK`).
3. **`examples/03-deep-patch-guard`** — A patch against a shared library that passes shallow checks but breaks an importer nested 5 levels deep (`web/src/views/time/form/app.infal`); `infal verify-patch --apply` catches the deep regression and leaves disk unchanged.
4. **`examples/04-mcp-taint-firewall`** — Zero-flag discovery and invocation of an external stdio MCP server via workspace `infal.mcp.json` (`mcpServers` format), followed by Infal's compile-time taint firewall (`TAINT_LEAK`) blocking unsanitized `[UNTRUSTED]` MCP output before `db.exec(...)` can even compile!
5. **`examples/05-goal-drift-and-progress`** — Locks a human-approved `infal.goals.json` constitution, reports exact discrete progress (`1/3`, `INCOMPLETE`), blocks 5 classes of AI requirement/scope drift (`DRIFT_BLOCKED`), and executes live VM showcase calls to emit a Human Outcome Showcase card + hard stop gate (`COMPLETE_READY_TO_STOP`, `3/3`).
6. **`examples/06-polyglot-eco-bridge`** — Wraps an existing Python library in 1 command (`infal caps wrap-py pricing_lib.py --name pricing`), calls it with zero flags from `.infal` (`PY_SHIPPING_CENTS:2100`), and blocks unsanitized `[UNTRUSTED]` Python output from entering `db.exec(...)` at compile time (`TAINT_LEAK`).
7. **`examples/07-v21-collaborative-clarification`** — Runs live MCP stdio (`infal_clarify_scan` / `infal_clarify_propose` / `infal_clarify_status`) + CLI `infal clarify review/confirm`: enforces static `L0`/`L1`/`L2` risk tiers, blocks risk downgrades (`RISK_DOWNGRADE_REJECTED`) and forged approvals (`PERMISSION_DENIED`), surfaces only L2 items in `SUPERVISED` mode, and runs in-policy `L2` `BRAIN_AUTO` with zero stalls in `AUTONOMOUS` robot mode.
8. **`examples/08-production-vault-and-studio`** — Initializes an Ed25519-signed Production Vault (`infal vault init|stage|promote`), blocks a subtly broken AI candidate via live shadow traffic replay (`infal shadow` -> `SHADOW_DIFF_BLOCKED` + exported `shadow_reg.infal`), verifies atomic `rev_0002 -> rev_0001` rollback, and launches the zero-code human delivery console via `infal studio pricing_v1.infal --port 4330 --traffic traffic.json`.
9. **`examples/09-python-strict-subset`** *(Optional Legacy Python Migration Bridge)* — Demonstrates migrating type-annotated Python 3 rules (`.py` -> `SafeIR`) through Infal's verification, taint firewall, fail-closed `PY_SUBSET_REJECTED`, mutation testing, Cranelift JIT, and shadow rollback gates.
10. **`examples/10-full-sentence-cnl`** *(Primary Language Showcase)* — Runs zero-`#`, zero-dotted-API Full-Sentence Controlled Natural Language (`demo.infal`) together with all **10** unified Full-Sentence CNL official kits (`web_kit`, `data_kit`, `agent_kit`, `auth_kit`, `ledger_kit`, `webhook_kit`, `schedule_kit`, `obs_kit`, `control_kit`, `robotics_bus_kit`) through `infal check --no-ai` and `infal test --no-ai`.
11. **`examples/11-opc-order-and-control-hub`** *(Flagship #1 Production Service)* — Multi-module OPC order billing, SQLite WAL + SQLite-indexed `std.tx` fenced idempotent refunds, PII masking, device telemetry safety gate, Web UI, Docker/Prometheus/systemd templates, and `scripts/soak_test.py` (`PROVED`, `27/27` tests; 60 s 24-concurrency release soak `111,777` reqs / `1,858.6 req/s`, `P95 = 20.53 ms`, flat `44–46 MB` RSS, `0` errors).
12. **`examples/12-robotics-closed-loop-sim`** *(Flagship #2 50 Hz Robotics Simulator + Linux SocketCAN HIL Bridge)* — Full-Sentence CNL 50 Hz real-time UDP joint controller (`PROVED`, `14/14` tests) driving a live rigid-body/thermal physics plant + HTML5 Canvas UI (`189/189` CRC-32 frames, `0` overruns, `15 µs` avg jitter on release Windows), plus `hil_bridge.py` / `HIL_GUIDE.md` verified on Ubuntu 24.04 Linux kernel `vcan0` SocketCAN (`105/105` CRC-32 frames, `40` E-stop frames, `0` OOB torque).
13. **`examples/13-voice-ai-robot-brain`** *(Voice AI Robot Brain, Reusable Ed25519 Skill Vault & `RoArm-M2-S` Native HTTP Control)* — Speak or type a command (e.g. `"帮我拿起桌面上的杯子"`) -> Cloud LLM (DeepSeek / Qwen / Gemini / Claude / OpenAI-compat; plus offline demo brain) writes a Full-Sentence CNL `.infal` skill -> passes 4-stage Infal gate (comment-stripped Constitution Audit + `infal check` `PROVED` + `infal test` + Ed25519 `infal sign` & 12/12 MIT 943-LOC TCB `infal verify`) -> persists in `skills_vault/` for `0 ms` LLM reuse across objects -> drives `RoArm-M2-S` over native `/js?json=` HTTP (built-in simulator or physical `192.168.4.1`; `test_suite_demo13.py` **`12/12` PASS** covering red-team spoofing, disk-tamper `VAULT_TAMPER_DETECTED`, runtime vision-hallucination `故障兜底` `T:210` E-stop, and raw-Python `TABLE_COLLISION` contrast).

<p align="center">
  <img src="docs/assets/demo13-voice-ai-robot-zh.gif" alt="Infal Demo 13 Voice AI Robot Brain, Signed Skill Reuse & Failsafe E-Stop Showcase" width="100%">
</p>

---

## Open Benchmark Results (`v0.60.0` Visual Dashboard, `v0.57.1` 4-Pillar Suite & `InfalBench v2.0`)

<p align="center">
  <img src="docs/assets/v060-benchmarks-en.png" alt="Infal v0.60.0 Performance, OS Netpoller, Cross-OS Soak and Live Docker DB Verification Dashboard" width="100%">
</p>

### `v0.57.1` 5-Language Head-to-Head Comparative Benchmark Suite
Full reproducible scripts and raw JSON logs are published in **[`benchmarks/v057_comparative/`](benchmarks/v057_comparative/README.md)** ([简体中文报告](benchmarks/v057_comparative/REPORT.zh-CN.md)), comparing **Infal `0.57.1`** against **Python `3.14.7` (`mypy --strict` + `pytest`)**, **TypeScript / Node.js `24.19.0` (V8)**, **Go `1.27.4`**, and **Rust `1.100.1` (`rustc -O`)**:

| Comparative Pillar | Infal `0.57.1` (`~13–15 MB`) | Python `3.14` | TypeScript (`Node 24`) | Go `1.27` | Rust `1.100` |
|---|---:|---:|---:|---:|---:|
| **Pillar 1: 12 Executable AI-Coding Safety & Governance Scenarios** *(zero external toolchain)* | **12 / 12 (`100%`)** | 0 / 12 (`0%`) | 0 / 12 (`0%`) | 0 / 12 (`0%`) | 0 / 12 (`0%`) |
| **Pillar 2: `W1_SENSOR_200K`** *(200k points, `Int64Slice` JIT, median)* | **1.253 ms** (`9.31×` vs Py) | 11.665 ms | 1.047 ms | 0.112 ms | 0.094 ms |
| **Pillar 2: `W2_JOBS_32K`** *(32k multi-slice, `Int64MultiSlice` JIT, median)* | **0.354 ms** (`13.0×` vs Py, **`1.05×` vs V8**) | 4.606 ms | 0.371 ms | 0.175 ms | 0.031 ms |
| **Pillar 2: `W3_ORDERS_8K`** *(8k `List<Map>`, columnar JIT, median)* | **0.286 ms** (`5.0×` vs Py) | 1.430 ms | 0.028 ms | 0.011 ms | 0.010 ms |
| **Pillar 2: `W4_PATROL_DP_9`** *(9-target subset DP, `Int64MultiSlice` + `JitListArena`)* | **0.744 ms** (**`4.83×` vs Py**, `11.3×` vs `v0.57.0`) | 3.594 ms | 0.379 ms | 0.238 ms | 0.035 ms |
| **Pillar 3: Live 3-Model Blind Runs** *(`deepseek-chat` API · `GPT 6.3 Astra` Codex · `Gemini 4 Neon` Web Chat)* | **9/9 single-file pass (`65` assumptions surfaced · `6/6` `SUPERVISED` blocked · `0/3` `AUTONOMOUS` stalls) · 5 cross-module counterexamples on `T4`** | 10/10 green · **0** surfaced · **0/7** risky blocks | — | — | — |
| **Pillar 4: Hardcore 5-Module & 4-Level Brownfield Evolution** *([`pillar4_hardcore/`](benchmarks/v057_comparative/pillar4_hardcore/README.md))* | **10 / 10 (`100%`) cross-module & evolution guards caught · `2/2` clean refactors pass (`48/48 STRONG`, `COMPLETE_READY_TO_STOP`)** | 0 / 10 (`0%`) built-in guards · `2/2` clean baselines pass | — | — | — |

### Multi-Model Evolution Harness (`InfalBench v2.0`)

Full reproducible harness, 12 tasks, 8 adapters, and sanitized raw logs are published in **[`benchmarks/infalbench/`](benchmarks/infalbench/README.md)** ([`results/v049_head_to_head/report.md`](benchmarks/infalbench/results/v049_head_to_head/report.md)).

**Strictly paired 9-task × 3-turn evolution matrix (72/72 zero-error completed live blind runs on `v0.49.0`)** comparing **Infal (`infal-nl` ZH & `infal-en` EN)** vs. **Python 3.14 (`mypy --strict` + `pytest`)** vs. **TypeScript (Node 24 native ESM)**:

| Model | Target | Paired Tasks | Pass@1 | Final Pass | Avg Repairs | Silent Defect | 3-Turn Evo (Reg Rate) | Mean Tokens (Primer) | Capability Probes |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `doubao-seed-2-1-lite-260915` | **`infal-nl`** | 9/9 | 66.7% | **100.0%** | **0.44** | **0.0%** | 88.9% (7.4%) | 63,438 (2,766) | **100% (9/9)** |
| `doubao-seed-2-1-lite-260915` | **`infal-en`** | 9/9 | 33.3% | **100.0%** | 0.89 | **0.0%** | **100.0% (3.7%)** | 61,008 (2,910) | **100% (9/9)** |
| `doubao-seed-2-1-lite-260915` | `python-strict` | 9/9 | 77.8% | **100.0%** | 0.44 | 0.0% | 88.9% (7.4%) | 39,145 (33) | 0% (0/9) |
| `doubao-seed-2-1-lite-260915` | `typescript` | 9/9 | **100.0%** | **100.0%** | **0.00** | 0.0% | 88.9% (7.4%) | **36,347** (186) | 0% (0/9) |
| `glm-5-3-flash-260828` (`low`) | **`infal-nl`** | 9/9 | 44.4% | 88.9% | 1.33 | **0.0%** | 66.7% (18.5%) | 78,816 (2,766) | **100% (9/9)** |
| `glm-5-3-flash-260828` (`low`) | **`infal-en`** | 9/9 | 22.2% | 88.9% | 1.78 | **0.0%** | **88.9%** (11.1%) | 66,938 (2,910) | **100% (9/9)** |
| `glm-5-3-flash-260828` (`low`) | `python-strict` | 9/9 | **88.9%** | **100.0%** | **0.44** | 0.0% | **88.9%** (7.4%) | **30,060** (33) | 0% (0/9) |
| `glm-5-3-flash-260828` (`low`) | `typescript` | 9/9 | **88.9%** | **100.0%** | 1.11 | 0.0% | 66.7% (14.8%) | 49,229 (186) | 0% (0/9) |

**Measured Runtime Performance (Windows `x86_64`)**:
- `sensor_200k` (200,000 points, `v0.49` AI-generated): Infal **`1.04–1.30 ms`** vs. Node 24 V8 `1.52–4.21 ms` (**1.2×–4.0× faster**) vs. Python 3.14 `12.64–13.53 ms` (**10.5×–12.1× faster**).
- `jobs_32k` (32,768 3-slice jobs): Infal JIT **`0.45–0.57 ms`** vs. Node 24 V8 `0.80–0.99 ms` (**1.4×–2.2× faster**) vs. Python 3.14 `3.89–3.96 ms` (**7.0×–8.8× faster**); on `v0.52+`, **9/9 (`100%`)** AI-style variants (including conditional non-empty record builders + local constant threshold tables) hit `Int64MultiSliceRecord` (**`0.15 ms`** kernel for 2×32,768 jobs = **`125.9×`** faster than FastVM).
- `orders_8k` (8,000 dynamic dict/string rows): accelerated on `v0.52+` from `6.573 ms` (`v0.51`) down to **`3.485 ms` 9-run median** (min **`3.193 ms`**, **`1.89×` faster** via FastVM superinstructions + monomorphic field IC).
- 9-target subset-DP patrol planning (`v0.47+` JIT list/slice-bool tiers): **`26.20 ms`** (**4.4×** faster than Python `116 ms`, **6.0×** faster than Node `157 ms`).
- Sustained `infal serve` + SQLite stress (`v0.53.0`, 90s, 16 concurrent clients): **110,132 requests** (`73,416` writes + `36,716` reads), **`0` errors**, **`1,221.4 req/s`**, P50 **`3.60 ms`**, P95 **`44.17 ms`**, 100% exact post-run SQLite consistency.

> *Transparent disclosures*: The 9-task table above is the `v0.49.0` baseline. In `v0.53.0` ([`results/v053_head_to_head/report.md`](benchmarks/infalbench/results/v053_head_to_head/report.md)), over-compressing the Primer to `613–861` tokens caused `IMMUTABILITY_ERROR` (`37/63`) and `#end`/`#file:` `NEEDS_CLARIFICATION` (`8/63`) to drop Turn-0 Pass@1 to `5.9%–8.8%`. In **`v0.54.0`** ([`results/v054_head_to_head/report.md`](benchmarks/infalbench/results/v054_head_to_head/report.md), quality-first Golden Primers + `#end`/`#file:` 1-hunk auto-repair patches + trailing `:` tolerance + `./std` guard; `glm` 24/24, `doubao` 22/24 + 2 `tier_c_01` API timeout/balance errors), strictly paired results rebounded far above both `v0.53` and `v0.49`: **Doubao `infal-nl` Pass@1 `0.0% → 88.9%` (`100%` final, `0.33` avg repairs, `56,966` total tokens — lowest ever!)**, **Doubao `infal-en` Pass@1 `22.2% → 77.8%` (`100%` final, `0.33` avg repairs)**, **GLM `infal-en` Pass@1 `0.0% → 60.0%` (`91.7%` 12-task final beating Python `83.3%`, `90.9%` 3-turn evolution beating Python `72.7%` and TS `81.8%`)**, **GLM `infal-nl` Pass@1 `0.0% → 70.0%`**, **`0.0%` (`0/43`) silent defects**, **`100%` (`36/36`) capability-probe blocking**, and `orders_8k` **`3.400 ms`** / `jobs_32k` **`0.454 ms`** / `sensor_200k` **`1.217 ms`**. Both remaining Primer details exposed in `v0.54.0` (removing `#policy: max_steps 500000` from Golden Examples and implementing `adt.unwrap` across compiler/VM) were resolved in **`v0.55.0`**. `typescript` ran under Node 24 native TS without `tsc` installed.

---

## What `.infal` Looks Like (Full-Sentence Controlled Natural Language)

Write plain-language policies, contracts, traits, business logic, and tests in a single `.infal` file (zero `#` prefixes required when declaring a `program:` / `程序：` header; see [README.zh-CN.md](README.zh-CN.md) for the Chinese version and [`examples/10-full-sentence-cnl/demo.infal`](examples/10-full-sentence-cnl/demo.infal) for a full runnable example):

```infal
program: Order & Sensor Rule Demo
policy: allow_table readings
policy: allow_domain example.invalid

fn convert, pure, params(reading: i64, offset: i64, scale: i64), returns i64
  pre: scale >= 1 and reading >= -10000 and reading <= 10000, msg "scale positive & reading in range"
  return (reading - offset) * scale

trait Describable
  fn describe, pure, params(self), returns str

struct Sensor, with id: str, temp_c: i64

impl Describable for Sensor
  fn describe, pure, params(self), returns str
    return "sensor:" + self.id + "=" + to_string(self.temp_c) + "C"

test convert_rule
  assert convert(9, 2, 3) == 21
```

```bash
infal primer --core --lang en            # Quality-first pure Controlled NL LLM primer (en|zh|ja|es)
infal check main_en.infal --no-ai --json # Types, effects, JIT contract probing, DB/HTTP checks & symbolic proof
infal test main_en.infal --no-ai --json  # Declarative tests, property tests, deterministic mocks & failure coverage
infal progress main_en.infal --json      # Compiler-computed completion %, stubs, parallel AST mutation & blockers
infal review main_en.infal --json        # 1-minute human ship-risk review card (permission/export/test deltas)
infal goal lock main_en.infal            # Freeze human Goal Constitution (infal.goals.json -> Ed25519/SHA-256 lock)
infal goal status main_en.infal --md     # Exact X/N per-goal status + remainingWork[] + COMPLETE_READY_TO_STOP gate
infal goal drift main_en.infal --md      # 6-class AI requirement/scope drift audit (tamper, creep, churn, regression)
infal goal showcase main_en.infal --md   # Live VM Human Outcome Showcase card (real inputs -> real outputs)
infal caps lock                          # Freeze workspace stdio/HTTP-SSE MCP schemas into offline infal.mcp.lock.json
infal serve app.infal --port 4320            # Async Tokio + TLS 1.3 + Prometheus /metrics + X-Trace-Id + SSE /_stream
infal clarify review main_en.infal --json     # V2.1 static L0/L1/L2 risk floor & collaborative assumption review
infal shadow base.ibc.json cand.infal --traffic t.json  # Zero-side-effect shadow traffic diff & regression export
infal vault stage main_en.infal && infal vault promote  # 5-gate Ed25519 signed production vault
infal serve --vault .infal-vault --rollback-on-errors 3 --record-traffic # Hot-swap, ms auto-rollback & PII-safe live capture
infal studio main_en.infal --port 4330        # Built-in zero-code human delivery console (zero Node, EN/ZH)
infal verify app.ibc.json --tcb-audit --md    # 943-LOC MIT open-source 12-invariant TCB verification audit
infal mcp                                     # Start built-in 27-tool MCP server for Claude Code / Codex / Cursor
```

---

## Honest Status, Scope & Current Limitations

| Dimension | Current State (`v0.60.0` — Controlled Production Preview) |
|---|---|
| **Positioning (What Infal Is / Is Not)** | **Is**: An **AI-native Full-Sentence Controlled Natural-Language programming language (`.infal`, ZH/EN/JA/ES) & verifiable production runtime** built primarily for application-layer software (APIs, commercial/ERP/data systems, AI agents, automation) and safe device/robotics control (`std.bytes`, `std.rt`, hard safety envelopes, `infal_embed`), complete with M:N virtual threads, event-driven OS Netpoller, formal verification, taint firewalls, collaborative clarification, Ed25519 auto-rollback Vault, and zero-code Studio.<br>**Is Not**: A bare-metal OS kernel / hard-RTOS interrupt language, nor a drop-in runtime for unmanaged third-party CPython/npm packages (external libraries connect via MCP, `infal caps wrap-py`/`wrap-node`, Wasm, or `infal_embed`). |
| **Runtime & Type-System Facts** | Pure-Rust compiler, FastVM (with colorless M:N virtual threads + OS `epoll`/`kqueue`/`WSAPoll` Netpoller), and Cranelift JIT with standard **64-bit signed `i64` / IEEE-754 `f64` / 128-bit `std.decimal`**, standard lazy `if`/`else` branching, native Rust UTF-8 strings (`str`), deterministic step/memory quotas, and **zero bundled local LLM**. *(Note: Infal is an independent pure-Rust toolchain and is unrelated to HVM2/Bend or interaction-combinator runtimes.)* |
| **Distribution** | Zero-dependency single-file binaries (`~13–17 MB`) + embeddable C ABI (`infal_embed`) natively built & verified across **Windows `x86_64`**, **macOS Apple Silicon (`arm64`)**, **Linux `x86_64`**, and **Linux `ARM64` (`aarch64`)**. |
| **Language Surface & Migration Bridge** | **Primary Language**: 4-language Full-Sentence Controlled Natural Language (`.infal`, `zh`/`en`/`ja`/`es`) with **10 unified official standard kits** (`web_kit`, `data_kit`, `agent_kit`, `auth_kit`, `ledger_kit`, `webhook_kit`, `schedule_kit`, `obs_kit`, `control_kit`, `robotics_bus_kit`).<br>**Optional Legacy Migration Bridge**: Python 3 Strict Subset (`.py -> SafeIR`, fail-closed `PY_SUBSET_REJECTED`) for incremental migration of existing Python rules onto the same verification/runtime engine. *(Legacy v2 orthogonal syntax is kept strictly for internal test compatibility.)* |
| **Verification, Goal Constitution, V2.1 Clarification & Production Vault** | Bilingual `#req`/`#需求` + **Project Goal Constitution (`infal goal`)** + **V2.1 Static `L0`/`L1`/`L2` Risk Floor & Collaborative Clarification (`infal clarify`)** + **PII-safe `--record-traffic` + `infal shadow` Replay, Ed25519 Signed Auto-Rollback Vault (`infal vault` / `infal serve --vault`), Zero-Code Delivery Console (`infal studio`), and MIT Open-Source 943-LOC Minimal TCB Verifier ([`verifier/`](verifier/README.md))** |
| **Concurrency, Performance & Robotics RT** | **M:N Virtual Threads & 100% Network/DB Netpoller (`main`)**: 10,000 concurrent virtual threads in **`143 ms`**, 2,000 concurrent 40 ms sleeps in **`82 ms`**, 1,001 live TCP socket fibers in **`1,718 ms`**, 160 barrier-held outbound `net.get` fibers in **`90 ms`**, 128 barrier-held TLS 1.3 handshakes in **`0.60 s`**, 128 barrier-held `redis.*` RESP3 fibers in **`0.10 s`**, 128 barrier-held `pg.*` v3.0 fibers in **`0.07 s`**, and 128 barrier-held `mysql.*` v10 binary fibers in **`0.19 s`** (0 carrier/BlockingPool pinning); `infal serve` Keep-Alive **`25,190 req/s`**; Flagship #1 60 s 24-concurrency release soak **`111,777` reqs / `1,858.6 req/s` (`P95 = 20.53 ms`, flat `44–46 MB` RSS, `0` errors)**; **24-hour (`86,400.62 s`) continuous Ubuntu 24.04 dual-workload soak [`4,711,516` real reqs, `0` errors, flat RSS `57.44 MB`/`15.71 MB`, flat FDs `36`/`26`, `100%` PG16+Redis7 pool hit](docs/SOAK_24H_UBUNTU_REPORT.md)**; flash-sale SQLite contention **`354.4 ms` (`0` oversells)**; 200 Hz RT loop **`1 µs` avg / `38 µs` max jitter (`0` overruns)** + fatal `RT_DEADLINE_OVERRUN` E-stop. Cranelift JIT beats Python 3.14 across **4/4 compute workloads (`4.83×`–`13.0×`)**; bare-Linux 5-minute soak passed `141,032` ops with `0` errors. |
| **Ecosystem Strategy** | Native **Local `stdio` + Remote Streamable HTTP/SSE** MCP Client Bridge (`infal.mcp.json`), 1-command **`infal caps wrap-py`/`wrap-node`**, pure-Rust **`wasmi` WebAssembly sandbox (`wasm.call`, `47.8 µs/call`)**, reverse C/Python/Node host embedding (**`infal_embed`** with Vault/PBC TCB verification, hot-reload & Cranelift JIT), pooled **PostgreSQL/MySQL/Redis**, and **27-tool built-in MCP Server** ([`mcp/server.json`](mcp/server.json)). |
| **Production Readiness & Known Limitations** | • **Current Stage — Controlled Production Preview**: Ready for targeted production pilots (high-risk billing/risk/compliance rule services behind `infal serve --vault`, single-developer/OPC services like [`examples/11-opc-order-and-control-hub/`](examples/11-opc-order-and-control-hub/README.md), and higher-level robotic skill supervision like [`examples/12-robotics-closed-loop-sim/`](examples/12-robotics-closed-loop-sim/README.md) above hardware E-stops); **not yet general-purpose GA** for large multi-team distributed systems or unbacked hard-RTOS actuators.<br>• **Open-Core Admission TCB vs. Private Compiler**: The **943-LOC minimal bytecode admission verifier & 10,000-iteration fuzzer ([`verifier/`](verifier/README.md))** plus all benchmarks, 12 demos, 10 kits, `scripts/soak_test.py`, and SDKs are **MIT open-source** (`cd verifier && cargo test --locked --release`). Core compiler/VM/Studio source remains private during preview; external paid security audit, multi-day 7×24 production soaking on your target host, and commercial Authenticode/Developer ID certificates (hooks wired in CI) are still ahead (verify `SHA256SUMS.txt`).<br>• **Verified vs. Still-Unverified External Environments**: In `v0.60.0`, PostgreSQL `16.15` (SCRAM-SHA-256 plain & TLS 1.3), MySQL `8.4.13` (cold `caching_sha2_password` RSA-OAEP-SHA1 & `SSLRequest` TLS 1.3), MariaDB `11.8.10`, and Redis `7` (AUTH plain & TLS 1.3) have been verified live on Ubuntu 24.04 Linux `x86_64` Docker containers at 72 concurrent `epoll` M:N virtual threads each (`72/72`, `0` errors), alongside a live **3-DB mid-flight crash-restart failover test (`227.2 ms` recovery, `0` crashes, transparent dead-pool eviction & re-pooling)**, Linux `12/12` demos, a 30 s 24-concurrency soak (`36,906` reqs, `0` errors), and Windows/Linux `infal_embed` v0.60 Python `ctypes` C ABI checks. Multi-node cloud/HA database failover clusters, real physical CAN/RS-485 robotics HIL hardware, multi-day 7×24 unattended soaks, and commercial Authenticode/Developer ID signing certs remain unverified / ahead.<br>• **Technical Boundaries**: Blocking **hostname DNS resolution, local filesystem `fs.*`, subprocess `proc.*`, and native `ffi.*`** calls share the bounded 64-thread `BlockingPool` (while the entire inbound & outbound network + DB client stack — TCP, UDP, WebSocket, IP/`localhost` HTTP & TLS 1.3/1.2 `https://`, `redis://`/`rediss://`, `pg.*` v3.0, and `mysql.*` v10 plain/TLS — runs event-driven on the OS Netpoller at 0 `BlockingPool` threads); `Map` keys support `str`, `i64`, and `bool` (floats/structs remain rejected by design); `std.tx` uses bounded-cache O(1) indexed SQLite WAL by default (legacy `.json` ledgers remain supported fail-closed); auto circuit-breaker rollback restores stateless code revisions but cannot undo already-committed external writes/payouts; pure CPU micro-kernels remain faster in Go/Rust AOT. |

See [ROADMAP.md](ROADMAP.md) for upcoming milestones.

---

## What's Inside This Repository

- **[`OPEN_CORE.md`](OPEN_CORE.md)** & **[`LICENSE-MIT`](LICENSE-MIT)** — Explicit Open-Core architecture & dual-license boundary (MIT Open Source vs. Proprietary preview binaries).
- **[`verifier/`](verifier/README.md)** — **MIT Open-Source 943-LOC Minimal Auditable TCB Verifier (`infal-ir` + `infal-verify` CLI + `15/15` red-team & `10,000`-iter fuzzer)** — zero compiler/VM dependencies; run `cd verifier && cargo test --locked --release`.
- **[`spec/`](spec/README.md)** — **MIT Open-Source Formal Specifications** (`IBC_FORMAT.md` `.ibc.json` wire protocol + machine-readable `infal-spec.json` & `infal-nl-spec.json`).
- **[`challenges/`](challenges/README.md)** — Two 5-minute public challenges: **[A. Break the 943-LOC MIT Gatekeeper](challenges/break-the-gatekeeper/README.md)** (`./verify.sh` / `.\verify.ps1` against signed `target_refund.ibc.json`) and **[B. AI Production Showdown](challenges/ai-production-showdown/README.md)** (bring your own Claude Code / Cursor / Codex + `score_showdown.py` objective scorer).
- **[`mcp/`](mcp/README.md)** — Official MCP Registry manifest (`server.json`) & setup guide for Infal's 27-tool MCP server (`infal mcp`).
- **[`benchmarks/v057_comparative/`](benchmarks/v057_comparative/README.md)** — **4-Pillar Comparative Benchmark Suite** (12 safety/governance scenarios, 4 bit-exact perf workloads × 5 languages, 3-model V2.1 blind runs, and **Pillar 4 hardcore 5-module & 4-level brownfield evolution suite** + raw JSON logs).
- **[`benchmarks/infalbench/`](benchmarks/infalbench/README.md)** — Reproducible **InfalBench v2.0** (12 tasks, 8 targets, 9 probes, 3 perf workloads + sanitized live head-to-head results).
- **[`examples/`](examples/README.md)** — **12** runnable demos (`python scripts/run-demos.py --infal <path>`), headlined by **Demo 11 (Flagship #1 OPC Order Billing & Cyber-Physical Safety Control Hub)**, **Demo 12 (Flagship #2 50 Hz Closed-Loop Robotics Physics Simulator)**, Demo 10 (Full-Sentence CNL + 10 unified official kits), Demo 8 (Production Vault, Shadow Replay & Zero-Code Studio), and Demo 9 (optional legacy Python 3 migration bridge), plus cross-platform [`scripts/soak_test.py`](scripts/soak_test.py).
- **[`docs/TCB_AUDIT_REPORT.md`](docs/TCB_AUDIT_REPORT.md)** — Minimal 943-LOC TCB verifier architecture, 12 invariants, 12 self-audit gaps closed, and 10,000-iteration adversarial fuzzing results.
- **[`docs/SOAK_24H_UBUNTU_REPORT.md`](docs/SOAK_24H_UBUNTU_REPORT.md)** — Completed 24-hour (`86,400.62 s`) Ubuntu 24.04 live dual-workload soak report (`4,711,516` real requests, `0` errors, flat RSS/FD, `100%` PG16+Redis7 pool reuse).
- **[`infal-harness`](https://github.com/unfalltable/infal-harness)** — Dedicated standalone zero-dependency upper-layer Agent & Robot Harness SDK (4-tier bounded SQLite memory, `Task ≠ Skill` distillation, `COMPOSE` multi-step orchestrator, closed-loop guards, and self-hosted `governance_kernel.infal`).
- **[`docs/REQUIREMENT_INFERENCE.md`](docs/REQUIREMENT_INFERENCE.md)** — Detailed specification of compile-time ZH/EN requirement inference, JIT probing, and DB/HTTP effect constraints.
- **[`docs/tutorial/`](docs/tutorial/README.md)** — Progressive 16-chapter tutorial with **21/21** automatically verified pure Controlled NL `.infal` code blocks (`python scripts/verify-tutorial.py --infal <path>`).
- **[`packages/`](packages/README.md)** — **10** composable pure-`.infal` standard kits (`web_kit`, `data_kit`, `agent_kit`, `auth_kit`, `ledger_kit`, `webhook_kit`, `schedule_kit`, `obs_kit`, `control_kit`, `robotics_bus_kit`) spanning web APIs, data/SQL, AI agents, HMAC/RBAC auth, commercial ledgers, webhook HMAC/retry/DLQ, Cron/distributed lease scheduling, W3C tracing/SLO/circuit-breaker observability, single-joint device control, and CAN 2.0B/multi-joint/TMR industrial robotics safety.
- **[`sdks/`](sdks/)** — Zero-dependency C / Python / Node host SDKs for `infal_embed` (supporting signed PBC/Vault TCB loading, hot reload, and Cranelift JIT).
- **[`ROADMAP.md`](ROADMAP.md)** & **[`SECURITY.md`](SECURITY.md)** — Public roadmap and private vulnerability reporting.

---

## Licensing & Usage Terms

- **Minimal Auditable TCB Verifier (`verifier/`), Examples (`examples/`), Kits (`packages/`), SDKs (`sdks/`), MCP Manifest (`mcp/`) & Benchmarks (`benchmarks/`)**: Open-sourced under **MIT** so anyone can audit the bytecode admission gatekeeper, run the 10,000-iteration fuzzer, and reproduce all benchmarks freely.
- **Precompiled Binaries & Official Docs**: Copyright © 2026 `unfalltable` — **All Rights Reserved**, licensed free of charge for **personal learning, technical evaluation, research, internal prototyping, and fair public benchmarking**. Binary redistribution, reverse engineering, or commercial hosting/embedding requires written permission. See [LICENSE](LICENSE) and [TRADEMARKS.md](TRADEMARKS.md).
- **Your Code**: You retain 100% ownership of all `.infal` programs and packages you build with Infal.
- **Core Compiler/VM/Studio Source**: Maintained in a separate private repository during the public preview phase.
