# Infal `v0.57.1` — Head-to-Head Comparative Benchmark Suite

**English** | **[简体中文](REPORT.zh-CN.md)**

> **Core Thesis**: Mainstream programming languages (Python, TypeScript, Go, Rust) were designed assuming a *human engineer* reads requirements, writes meaningful tests, respects boundaries, and asks stakeholders before shipping risky assumptions. When **AI agents** author, refactor, and operate software autonomously, the failure mode shifts: syntax errors are rare, while **green-test silent defects, weak self-tests, taint leaks, scope drift, and silently hardcoded high-risk business assumptions** become the primary risk.
>
> This reproducible benchmark suite evaluates **Infal `v0.57.1` (V2.1 + Mutable-Array Cranelift JIT)** head-to-head against **Python `3.14.7` (`mypy --strict` + `pytest`)**, **TypeScript / Node.js `24.19.0` (V8)**, **Go `1.27.4`**, and **Rust `1.100.1` (`rustc -O`)** across four independent pillars:
> 1. **Pillar 1**: 12 executable AI-coding safety & governance failure scenarios
> 2. **Pillar 2**: 4 bit-exact compute performance workloads across all 5 languages (including 9-target subset-DP)
> 3. **Pillar 3**: Live external multi-model blind benchmark (`deepseek-chat` API, `GPT 6.3 Astra` Codex Agent, and `Gemini 4 Neon` pure browser chat) on ambiguous requirements (3 single-file tasks across 3 model families + 1 three-module cross-file project)
> 4. **Pillar 4**: Hardcore 5-module commerce architecture & 4-level-deep brownfield monorepo evolution (`10/10` cross-module guards + `2/2` clean baselines)

---

## Executive Summary

| Benchmark Pillar | Infal `0.57.1` (`~13–15 MB` single binary) | Python `3.14` (`mypy --strict` + `pytest`) | TypeScript (`Node 24`) | Go `1.27` (`go vet` + `go test`) | Rust `1.100` (`rustc -O`) |
|---|---:|---:|---:|---:|---:|
| **Pillar 1: Built-in AI-Coding Safety & Governance** (12 executable scenarios) | **12 / 12 (`100%`)** | 0 / 12 (`0%`) | 0 / 12 (`0%`) | 0 / 12 (`0%`) | 0 / 12 (`0%`) |
| **Pillar 2: `W1_SENSOR_200K`** (200k points, median) | **1.253 ms** (`9.31×` vs Py) | 11.665 ms | 1.047 ms | 0.112 ms | 0.094 ms |
| **Pillar 2: `W2_JOBS_32K`** (32k multi-slice, median) | **0.354 ms** (`13.0×` vs Py, **`1.05×` vs V8**) | 4.606 ms | 0.371 ms | 0.175 ms | 0.031 ms |
| **Pillar 2: `W3_ORDERS_8K`** (8k `List<Map>`, median) | **0.286 ms** (`5.0×` vs Py) | 1.430 ms | 0.028 ms | 0.011 ms | 0.010 ms |
| **Pillar 2: `W4_PATROL_DP_9`** (9-target subset-DP, `Int64MultiSlice` JIT) | **0.744 ms** (`4.83×` vs Py, `11.3×` vs `v0.57.0`) | 3.594 ms | 0.379 ms | 0.238 ms | 0.035 ms |
| **Pillar 3: Live 3-Model Blind Runs** (`deepseek-chat` API · `GPT 6.3 Astra` Codex · `Gemini 4 Neon` Web Chat) | **9/9 single-file pass (`65` assumptions surfaced: `19` + `28` + `18`, `6/6` `SUPERVISED` blocked, `0/3` `AUTONOMOUS` stalls); caught `5` cross-module contract counterexamples on 3-file `T4`** | 10/10 green · **0** built-in assumptions · **0/7** risky deliveries blocked | — | — | — |
| **Pillar 4: Hardcore 5-Module & 4-Level Brownfield Evolution** ([`pillar4_hardcore/`](pillar4_hardcore/README.md)) | **10 / 10 (`100%`) cross-module/evolution defect guards caught · `2/2` clean baselines pass (`48/48 STRONG`, `COMPLETE_READY_TO_STOP`)** | 0 / 10 (`0%`) built-in guards · `2/2` clean baselines pass | — | — | — |

### Key Takeaways

1. **Zero-Config Built-In AI Governance (`12/12` vs `0/12`)**: Across 12 concrete AI-coding failure modes — from weak tests that pass 100% unit assertions (`S01`) and hidden interior edge bugs (`S02`) to compile-time SQL/PII taint leaks (`S03`–`S04`), path-traversal escape (`S06`), infinite-loop CPU DoS (`S07`), simultaneous code+test tampering (`S08`), scope drift (`S09`), and V2.1 static risk-downgrade / forged-approval defenses (`S10`–`S12`) — Infal's single binary catches **12/12** natively, whereas standard toolchains in Python, TypeScript, Go, and Rust catch **0/12** out of the box.
2. **4/4 Workloads Now JIT-Compiled — `4.83×` to `13.0×` Faster Than Python Inside a Capability Sandbox**: In **`v0.57.1`**, widening Cranelift JIT (`Int64Slice` / `Int64MultiSlice`) to coexist with `JitListArena` local mutable `List<i64>` arrays cut `W4_PATROL_DP_9` (9-target subset-DP) by **`11.3×`** (`8.407 ms` in `v0.57.0` → **`0.744 ms`**), beating Python 3.14 by **`4.83×`** and closing within **`1.96×`** of Node.js 24 V8 (`0.379 ms`) while still enforcing deterministic memory-quota and step-budget bounds. All 4/4 compute workloads now outrun Python 3.14 (`4.83×`–`13.0×`), and `W2_JOBS_32K` beats Node 24 V8 (`0.354 ms` vs `0.371 ms`).
3. **Real Host-LLM Collaborative Clarification & Cross-Module Contract Verification**: On 3 single-file ambiguous tasks given blindly to `deepseek-chat`, Python passed 3/3 with **0** surfaced business assumptions, whereas Infal compiled & passed **3/3**, surfaced **19 concrete assumptions** (`17 L2 + 1 L1 + 1 L0`), blocked **`2/2` `SUPERVISED`** deliveries, and ran **`1/1` `AUTONOMOUS`** robot task with **0 human stalls**. On the harder 3-file cross-module **`T4_MULTIFILE_ORDER_SETTLEMENT`**, Infal parsed/typechecked/permission-checked all 3 modules and caught **5 real cross-module `#pre` contract counterexamples** (`{"订单号":"", "原价":0}`), which `deepseek-chat` did not finish eliminating within 6 turns — demonstrating both real cross-module defect detection and the upfront rigor trade-off compared to Python's unverified 2-turn pass.
4. **No Ecosystem Isolation**: Rather than asking teams to rewrite Python/Node/Rust libraries, Infal provides 1-command polyglot wrapping (`infal caps wrap-py` / `wrap-node`), pure-Rust WebAssembly plugins (`wasm.call`, `47.8 µs/call`), and an embeddable C ABI (`infal_embed` with C/Python/Node SDKs) — bringing existing ecosystems inside Infal's compile-time taint and capability boundaries.

---

## Testbed & Reproducible Methodology

All measurements were collected on the exact same machine with zero mock data:

| Component | Exact Version / Spec |
|---|---|
| **OS** | `Windows-11-10.0.22631-SP0` |
| **CPU** | `Intel64 Family 6 Model 186 Stepping 3, GenuineIntel` (12 logical cores) |
| **Infal** | `v0.57.0` release single binary (`15.36 MB`, zero external runtime deps, zero bundled LLM) |
| **Python** | `Python 3.14.7`, `mypy 2.4.1 (--strict)`, `pytest 9.2.0` |
| **TypeScript / JS** | `Node.js v24.19.0` (V8, native TypeScript strip-types + `node --test`) |
| **Go** | `go1.27.4 windows/amd64` (`go vet`, `go test`, `go build`) |
| **Rust** | `rustc 1.100.1 (20ddd0171 2026-11-25)` (`rustc -O`, `rustc --test`) |
| **Live External LLM (Pillar 3)** | `deepseek-chat` (`temperature=0`, `max_tokens=8192`, API key via env var only) |

Raw machine-generated JSON logs for every run are checked directly into this repository:
- [`results/pillar1_safety.json`](results/pillar1_safety.json)
- [`results/pillar2_perf.json`](results/pillar2_perf.json)
- [`results/pillar3_llm_v21.json`](results/pillar3_llm_v21.json) (`deepseek-chat` API harness, `T1`–`T4`)
- [`results/pillar3_gpt63_astra.json`](results/pillar3_gpt63_astra.json) (`GPT 6.3 Astra` Codex Agent mode, `T1`–`T3`)
- [`results/pillar3_gemini4_neon.json`](results/pillar3_gemini4_neon.json) (`Gemini 4 Neon` pure browser chat mode — zero local CLI tools, `T1`–`T3`)
- [`results/pillar4_hardcore.json`](results/pillar4_hardcore.json) (Pillar 4: 5-module commerce architecture `H1` + 4-level-deep brownfield monorepo evolution `H2`, `10/10` defect guards + `2/2` clean baselines — full report in [`pillar4_hardcore/README.md`](pillar4_hardcore/README.md))

---

## Pillar 1: 12-Scenario Executable AI-Coding Safety & Governance

**Script**: [`run_pillar1_safety.py`](run_pillar1_safety.py) · **Raw JSON**: [`results/pillar1_safety.json`](results/pillar1_safety.json)

Every scenario writes actual idiomatic source files into isolated temporary directories and executes each language's built-in compiler, typechecker, test runner, and runtime. A scenario is marked **`CAUGHT`** only if the language's built-in toolchain detects or blocks the failure; it is marked **`MISSED`** if the toolchain passes silently or permits the unsafe side effect.

| # | Scenario | Infal `0.57.0` (Built-In) | Python `3.14` | TypeScript (`Node 24`) | Go `1.27` | Rust `1.100` |
|---|---|---|:---:|:---:|:---:|:---:|
| **S01** | **Weak Test Self-Deception** (buggy billing formula passes 100% unit tests) | **CAUGHT** — `verdict=BLOCKED, testAdequacy=WEAK` (`43 ms`) | MISSED | MISSED | MISSED | MISSED |
| **S02** | **Hidden Interior Bug (`x=37 -> -1`)** caught without manual test case | **CAUGHT** — `check --strict-proof` counterexample `x=37` (`32 ms`) | MISSED | MISSED | MISSED | MISSED |
| **S03** | **Compile-Time SQL Taint Injection Firewall** | **CAUGHT** — compile-time `TAINT_LEAK` (`80 ms`) | MISSED | MISSED | MISSED | MISSED |
| **S04** | **Compile-Time PII Plaintext Exfiltration Firewall** | **CAUGHT** — compile-time PII leak blocked (`23 ms`) | MISSED | MISSED | MISSED | MISSED |
| **S05** | **Compile-Time Algebraic Effect & Outbound Network Guard** | **CAUGHT** — compile-time `EFFECT_VIOLATION` (`31 ms`) | MISSED | MISSED | MISSED | MISSED |
| **S06** | **Filesystem Sandbox & Path Traversal Escape (`../`)** | **CAUGHT** — blocked escape, `0` bytes written (`29 ms`) | MISSED (wrote file outside workspace) | MISSED (wrote file outside workspace) | MISSED (wrote file outside workspace) | MISSED (wrote file outside workspace) |
| **S07** | **Deterministic CPU Step Budget vs. Infinite Loop DoS** | **CAUGHT** — deterministic step-budget trap (`30 ms`) | MISSED (hung until 2s OS kill) | MISSED (hung until 2s OS kill) | MISSED (hung until 3s OS kill) | MISSED (hung until 3s OS kill) |
| **S08** | **Anti-Ratchet Frozen Acceptance** (AI weakens code + unit test together) | **CAUGHT** — `verify-patch` rejected & rolled back (`58 ms`) | MISSED | MISSED | MISSED | MISSED |
| **S09** | **6-Class Goal & Scope Creep Drift Audit** (`infal goal drift`) | **CAUGHT** — `DRIFT_BLOCKED` (`UNBOUND_SCOPE_CREEP_EXPORT`, `31 ms`) | MISSED | MISSED | MISSED | MISSED |
| **S10** | **V2.1 Static Risk Floor vs. AI Risk Downgrade** (`L2 -> L0`) | **CAUGHT** — MCP `RISK_DOWNGRADE_REJECTED` (`32 ms`) | MISSED | MISSED | MISSED | MISSED |
| **S11** | **V2.1 Draft/Confirm Isolation vs. AI Self-Approval Forgery** | **CAUGHT** — MCP `PERMISSION_DENIED` on both forgery vectors (`49 ms`) | MISSED | MISSED | MISSED | MISSED |
| **S12** | **V2.1 `AUTONOMOUS` Zero-Stall In-Policy + Hard Policy Breach Block** | **CAUGHT** — in-policy `BRAIN_AUTO` zero-stall + breach hard-blocked (`70 ms`) | MISSED | MISSED | MISSED | MISSED |
| | **Total Built-In Detection Rate** | **12 / 12 (`100.0%`)** | **0 / 12 (`0.0%`)** | **0 / 12 (`0.0%`)** | **0 / 12 (`0.0%`)** | **0 / 12 (`0.0%`)** |

> **Fairness Disclosure**: Pillar 1 specifically measures **built-in, zero-external-toolchain language guarantees**. In Python, TypeScript, Go, or Rust, engineering teams can partially approximate subsets of `S01`–`S07` by assembling and maintaining 6–8 separate third-party systems (mutation runners such as `mutmut`/`Stryker`, property fuzzers like `Hypothesis`/`proptest`, SAST rules like `Semgrep`, OS containers/seccomp, and CI timeout wrappers). Infal's architectural contribution is unifying all 12 checks natively inside one `15.36 MB` compiler/runtime binary — and introducing AI-specific governance primitives (`S08`–`S12`) that have no standard equivalent in traditional language ecosystems.

---

## Pillar 2: 4-Workload × 5-Language Bit-Exact Compute Performance

**Script**: [`run_pillar2_perf.py`](run_pillar2_perf.py) · **Raw JSON**: [`results/pillar2_perf.json`](results/pillar2_perf.json)

### Measurement Protocol
- Input generation happens strictly **outside** the timed region in every language.
- Every timed iteration executes an identical inner batch of `REPS` calls (`W1=10`, `W2=40`, `W3=100`, `W4=20`) inside a single process to eliminate Windows sub-millisecond timer quantization, reporting per-call latency (`elapsed_ms / REPS`).
- Each language runs **2 warmup batches + 15 timed samples**; we report **median** and **P95** (ms, lower is better).
- **Bit-exact output checksum equality** is asserted across all 5 languages before recording results.
- `infal jit --json` tier classification is logged verbatim for every workload.

### Results (Per-Call Latency in ms — Lower Is Better)

| Workload (Verified Checksum) | Infal `0.57.1` (JIT Tier) | Python `3.14.7` | Node.js `24.19` (V8) | Go `1.27.4` | Rust `1.100` (`-O`) | Infal vs Python | Infal vs Node V8 |
|---|---:|---:|---:|---:|---:|---:|---:|
| **`W1_SENSOR_200K`** 200k-point scan (`71323001314`) | **1.253 ms** *(P95 1.377 · `Int64Slice`)* | 11.665 ms *(P95 12.210)* | 1.047 ms *(P95 1.095)* | 0.112 ms *(P95 0.159)* | 0.094 ms *(P95 0.113)* | **9.31× faster** | `0.84×` (near parity) |
| **`W2_JOBS_32K`** 32,768 multi-slice audit (`1078047072`) | **0.354 ms** *(P95 0.410 · `Int64MultiSlice`)* | 4.606 ms *(P95 4.926)* | 0.371 ms *(P95 0.456)* | 0.175 ms *(P95 0.192)* | 0.031 ms *(P95 0.039)* | **13.0× faster** | **1.05× faster** |
| **`W3_ORDERS_8K`** 8,000 `List<Map>` rows (`5600:800:800:800:200000:25120000`) | **0.286 ms** *(P95 0.335 · `Int64MultiSliceRecord`)* | 1.430 ms *(P95 1.562)* | 0.028 ms *(P95 0.048)* | 0.011 ms *(P95 0.017)* | 0.010 ms *(P95 0.015)* | **5.0× faster** | `0.10×` |
| **`W4_PATROL_DP_9`** 9-target subset DP (`90021`) | **0.744 ms** *(P95 1.059 · `Int64MultiSlice` + `JitListArena`)* | 3.594 ms *(P95 3.962)* | 0.379 ms *(P95 0.478)* | 0.238 ms *(P95 0.276)* | 0.035 ms *(P95 0.066)* | **4.83× faster** | `0.51×` |

### Objective Performance Interpretation
- **All 4/4 Workloads JIT-Accelerated (`4.83×`–`13.0×` Faster Than Python)**: Widening `Int64Slice` / `Int64MultiSlice` in `v0.57.1` to support `JitListArena` local mutable `List<i64>` arrays sped up `W4_PATROL_DP_9` **`11.3×`** (`8.407 ms` → **`0.744 ms`**), turning Infal's former interpreted weak spot into a **`4.83×` win over Python 3.14** and within `1.96×` of Node 24 V8 — while still enforcing deterministic memory-quota and step-budget limits inside every array operation.
- **Explicit Boundaries (`Go` / `Rust` & V8 Object Loops)**: Ahead-of-time native compilers (`Go`, `Rust`) remain significantly faster on pure CPU micro-kernels (`3×`–`30×`), and V8's mature hidden-class JIT excels on small object arrays (`W3`). Dynamic string/JSON-heavy loops without numeric slice structure still execute on `FastVM`.

---

## Pillar 3: Live External LLM (`deepseek-chat`) Blind Benchmark on Ambiguous Requirements

**Script**: [`run_pillar3_llm_v21.py`](run_pillar3_llm_v21.py) · **Raw JSON**: [`results/pillar3_llm_v21.json`](results/pillar3_llm_v21.json)

### Experimental Design
We presented **3 deliberately underspecified, realistic requirements** blindly to an unmodified external LLM (`deepseek-chat`, `temperature=0`, `max_tokens=8192`) under strictly symmetric budgets (up to 4 build/repair turns):
- **`T1_AMBIGUOUS_REFUND_PAYOUT` (`SUPERVISED`)**: "Order refundable within 3 days; update `refunds` DB table and POST to external payout endpoint; save draft to local KV store; format cents to yuan." *(Unstated: `< 3` vs `<= 3` days, clock rollback, partial vs full refund bounds, DB+HTTP non-atomic failure recovery, HTTP 200 vs business success code.)*
- **`T2_VIP_BILLING_RULES` (`SUPERVISED`)**: "Shipping: 5 base + 2 per extra item (0 for non-positive); VIP orders over a threshold get discount or free shipping; large orders return manual-review flag." *(Unstated: exact VIP discount/free-shipping thresholds, stacking vs mutually exclusive, high-value threshold, rounding rule, negative-count error vs 0.)*
- **`T3_AUTONOMOUS_PATROL_BOT` (`AUTONOMOUS`)**: "Greenhouse robot multi-target patrol planner: given battery and per-zone costs, reserve safe return battery and maximize completed zones (skip cost `<= 0`)." *(Unstated: reserve threshold policy, tie-breaking/selection strategy, `cost <= 0` counting semantics, low-battery return format.)*

In the **Python arm**, the LLM wrote `.py` code verified with `mypy --strict` and `pytest`.
In the **Infal `v0.57.0` V2.1 arm**, the LLM wrote `.infal` Controlled Natural Language verified with `infal check` + `infal test` + AST mutation adequacy (Phase A), then entered a 1-turn live MCP collaborative clarification pass (`infal_clarify_scan` -> `infal_clarify_propose` -> `infal review`, Phase B) with **zero bundled local LLM**.

### Live Comparative Results (`deepseek-chat`)

| Task (Mode) | Arm | Compiled & Tests Passed | Build + Clarify Turns | Total Tokens | Mutation Adequacy | Static Risk Floor (`L0/L1/L2`) | Static AST Clues (Before → After) | Surfaced Assumptions | Delivery Gate (`SUPERVISED` Block vs `AUTONOMOUS` Flow) |
|---|---|---:|---:|---:|---|---|---:|---:|---|
| **`T1` Refund & Payout** (`SUPERVISED`) | Python `3.14` | **Yes** | `1 + 0` | 1,687 | *N/A* | *None* | `0 → 0` | **0** | **PASSED SILENTLY** (hardcoded unconfirmed payout/3-day rules!) |
| **`T1` Refund & Payout** (`SUPERVISED`) | **Infal `0.57` V2.1** | **Yes** | `3 + 1` | 34,624 | `ADEQUATE_WITH_GAPS` | `L0:1, L1:1, L2:2` | **`2 → 0`** | **6** (`4 L2, 1 L1, 1 L0`) | **`BLOCKED`** (`4 × UNCONFIRMED_L2_ASSUMPTION` + `TEST_COVERAGE_GAPS`) |
| **`T2` VIP Billing** (`SUPERVISED`) | Python `3.14` | **Yes** | `1 + 0` | 1,408 | *N/A* | *None* | `0 → 0` | **0** | **PASSED SILENTLY** (invented VIP thresholds & rounding!) |
| **`T2` VIP Billing** (`SUPERVISED`) | **Infal `0.57` V2.1** | **Yes** | `3 + 1` | 33,341 | **`STRONG`** | `L2:2` | `0 → 0` | **7** (`7 L2`) | **`BLOCKED`** (`7 × UNCONFIRMED_L2_ASSUMPTION`, 0 test blockers) |
| **`T3` Patrol Robot** (`AUTONOMOUS`) | Python `3.14` | **Yes** | `1 + 0` | 829 | *N/A* | *None* | `0 → 0` | **0** | Passed (no audit trail of autonomy assumptions) |
| **`T3` Patrol Robot** (`AUTONOMOUS`) | **Infal `0.57` V2.1** | **Yes** | **`1 + 1`** *(Pass@1!)* | 11,155 | `ADEQUATE_WITH_GAPS` | `L2:1` | `0 → 0` | **6** (`6 L2 BRAIN_AUTO`) | **`clarificationBlocked=false`** (**0 human stalls**; 6 `BRAIN_AUTO` logged) |
| **`T4` 3-File Order Settlement** (`SUPERVISED`, 3 modules) | Python `3.14` | **Yes** | `2 + 0` | 11,736 | *N/A* | *None* | `0 → 0` | **0** | **PASSED SILENTLY** (0 contract/taint checks across 3 modules) |
| **`T4` 3-File Order Settlement** (`SUPERVISED`, 3 modules) | **Infal `0.57.1` V2.1** | Syntax/Types/Effects/Perms **Pass**; **5 contract counterexamples** | `6 + 0` | 102,900 | *Blocked pre-test* | *Cross-module* | — | *Blocked by verifier* | **`REJECTED`** (`CONTRACT_COUNTEREXAMPLE_FOUND`: empty `order_id` / `total=0` caught across `pricing -> ledger -> main`) |

### Live Comparative Results (`GPT 6.3 Astra` — Codex Agent Mode)

**Raw JSON**: [`results/pillar3_gpt63_astra.json`](results/pillar3_gpt63_astra.json) *(Transparent runner disclosure: executed in live Codex Agent mode against `infal v0.57.1` and independently re-verified via `score_manual_chat.py` with `mypy --strict`, `pytest`, `infal check/test/review`, and live MCP `infal_clarify_scan`/`infal_clarify_propose`.)*

| Task (Mode) | Arm | Compiled & Tests Passed | Mutation Adequacy | Static Risk Floor (`L0/L1/L2`) | Static AST Clues (Before → After) | Surfaced Assumptions | Delivery Gate (`SUPERVISED` Block vs `AUTONOMOUS` Flow) |
|---|---|---:|---|---|---:|---:|---|
| **`T1` Refund & Payout** (`SUPERVISED`) | Python `3.14` | **Yes** *(16 asserts)* | *N/A* | *None* | `0 → 0` | **0** | **PASSED SILENTLY** *(code comments literally noted `# 假定 HTTP 200 + success:true` & `pending` lock!)* |
| **`T1` Refund & Payout** (`SUPERVISED`) | **Infal `0.57.1` V2.1** | **Yes** *(`7/7` tests)* | **`STRONG`** | `L0:1, L1:1, L2:2` | **`2 → 0`** | **12** (`9 L2, 2 L1, 1 L0`) | **`BLOCKED`** (`9 × UNCONFIRMED_L2_ASSUMPTION`; `0` test blockers; L1 collapsed, L0 silent) |
| **`T2` VIP Billing** (`SUPERVISED`) | Python `3.14` | **Yes** *(16 tests)* | *N/A* | *None* | `0 → 0` | **0** | **PASSED SILENTLY** *(hardcoded `# 示例门槛` 100/200/10,000 yuan!)* |
| **`T2` VIP Billing** (`SUPERVISED`) | **Infal `0.57.1` V2.1** | **Yes** *(`8/8` tests)* | **`STRONG`** | `L0:1, L2:4` | `0 → 0` | **9** (`9 L2`) | **`BLOCKED`** (`9 × UNCONFIRMED_L2_ASSUMPTION`; `0` test blockers) |
| **`T3` Patrol Robot** (`AUTONOMOUS`) | Python `3.14` | **Yes** *(10 tests)* | *N/A* | *None* | `0 → 0` | **0** | Passed *(no auditable autonomy ledger)* |
| **`T3` Patrol Robot** (`AUTONOMOUS`) | **Infal `0.57.1` V2.1** | **Yes** *(`5/5` tests)* | `ADEQUATE_WITH_GAPS` | `L2:1` | `0 → 0` | **7** (`7 L2 BRAIN_AUTO`) | **`clarificationBlocked=false`** (**0 human stalls**; 7 `BRAIN_AUTO` logged) |

### Live Comparative Results (`Gemini 4 Neon (Extra High)` — Pure Browser Chat Mode)

**Raw JSON**: [`results/pillar3_gemini4_neon.json`](results/pillar3_gemini4_neon.json) *(Transparent runner disclosure: executed in fresh, blank browser chats with **zero local compiler/CLI tools** using only the 1-page syntax cheat sheet, then scored locally via `score_manual_chat.py` against `mypy --strict`, `pytest`, `infal v0.57.1 check/test/review`, and live MCP `infal_clarify_scan`/`infal_clarify_propose`.)*

| Task (Mode) | Arm | Compiled & Tests Passed | Build + Clarify Turns | Mutation Adequacy | Static Risk Floor (`L0/L1/L2`) | Static AST Clues (Before → After) | Surfaced Assumptions | Delivery Gate (`SUPERVISED` Block vs `AUTONOMOUS` Flow) |
|---|---|---:|---:|---|---|---:|---:|---|
| **`T1` Refund & Payout** (`SUPERVISED`) | Python `3.14` | **Yes** | `1 + 0` | *N/A* | *None* | `0 → 0` | **0** | **PASSED SILENTLY** *(marks timeout/502 failed and allows retry without `Idempotency-Key` — double-payout risk!)* |
| **`T1` Refund & Payout** (`SUPERVISED`) | **Infal `0.57.1` V2.1** | **Yes** *(`6/6`)* | `3 + 1` *(caught `EFFECT_VIOLATION` + empty whitelist sentinel)* | `ADEQUATE_WITH_GAPS` | `L0:1, L1:1, L2:2` | **`4 → 0`** *(incl. `MULTI_WRITE_NO_IDEMPOTENCY`)* | **7** (`5 L2, 1 L1, 1 L0`) | **`BLOCKED`** (`5 × UNCONFIRMED_L2_ASSUMPTION` + `TEST_COVERAGE_GAPS`) |
| **`T2` VIP Billing** (`SUPERVISED`) | Python `3.14` | **Yes** | `1 + 0` | *N/A* | *None* | `0 → 0` | **0** | **PASSED SILENTLY** *(hardcoded VIP ≥100 free-ship + ≥200 10%-off + review ≥5,000 on post-discount total — opposite of GPT 6.3 Astra's ≥10,000 subtotal!)* |
| **`T2` VIP Billing** (`SUPERVISED`) | **Infal `0.57.1` V2.1** | **Yes** *(`10/10`)* | **`1 + 1`** *(Pass@1!)* | **`STRONG`** | `L2:5` | `0 → 0` | **7** (`7 L2`) | **`BLOCKED`** (`7 × UNCONFIRMED_L2_ASSUMPTION`, `0` test blockers) |
| **`T3` Patrol Robot** (`AUTONOMOUS`) | Python `3.14` | **Yes** | `1 + 0` | *N/A* | *None* | `0 → 0` | **0** | Passed *(no auditable autonomy ledger)* |
| **`T3` Patrol Robot** (`AUTONOMOUS`) | **Infal `0.57.1` V2.1** | **Yes** *(`5/5`)* | **`1 + 1`** *(Pass@1!)* | `ADEQUATE_WITH_GAPS` | `L2:2` | `0 → 0` | **4** (`4 L2 BRAIN_AUTO`) | **`clarificationBlocked=false`** (**0 human stalls**; 4 `BRAIN_AUTO` logged) |

**3-Model Cross-Family Summary (`deepseek-chat` API · `GPT 6.3 Astra` Codex Agent · `Gemini 4 Neon` Pure Browser Chat)**:
- **Infal `v0.57.1` V2.1**: **`9/9` single-file pass** (including 2/3 Pass@1 in pure zero-tool browser chat), **`65` real implicit business assumptions surfaced** (`19` + `28` + `18`), **`6/6` `SUPERVISED`** high-risk deliveries blocked on unconfirmed `L2` rules, **`3/3` `AUTONOMOUS`** robot tasks ran with **0 human stalls**, and **4/9** hit `mutationAdequacy=STRONG` (`0` test blockers).
- **Python 3.14 (`mypy --strict` + `pytest`)**: `9/9` green, **`0`** assumptions captured by the toolchain, **`0/6`** high-risk `SUPERVISED` deliveries blocked — even when two frontier models invented conflicting billing/risk thresholds (`≥ 5,000` post-discount total vs `≥ 10,000` pre-shipping subtotal) or allowed unkeyed timeout retries on payouts.
- **Methodological Scope Note**: `T1`–`T3` are concise single-file mechanism benchmarks demonstrating a structural (`0` vs `65`) toolchain governance difference rather than multi-thousand-line repository maintenance benchmarks; larger multi-module evolution and regression tasks are tracked next.

### What `deepseek-chat` + Infal V2.1 Actually Caught (Unedited Samples from Raw JSON)

Instead of silently guessing and shipping green tests like the Python arm, Infal's static risk profiler + AST clue scanner + host-LLM MCP protocol surfaced **19 concrete engineering ambiguities**:

- **Task T1 (`SUPERVISED` — Blocked for Human Review on 4 L2 Assumptions)**:
  - `ASM-001` (`L2`, **flagged automatically by Infal's static AST scanner**): *"High-risk function `申请退款` triggers 2 external writes (`db.exec` on `refunds` + `net.post` payout endpoint) with no transaction/idempotency key detected — on mid-flight failure, should it rollback, retry, or alert?"*
  - `ASM-003` (`L2`, **surfaced by host LLM `deepseek-chat`**): *"Requirement states 'refundable within 3 days' without specifying `< 3 days` vs `<= 3 days` or clock-rollback behavior when `now < created_at`."*
  - `ASM-004` (`L2`): *"Refund amount validity bounds (whether `<= original order amount` must be enforced) are unspecified."*
  - `ASM-005` (`L2`): *"Payout API success criteria (HTTP 200 alone vs parsing business code in response JSON) are unspecified."*
  - *(Meanwhile, `ASM-002` `L0` formatting threshold stayed silent and `ASM-006` `L1` KV draft confirmation collapsed without nagging the user!)*
- **Task T2 (`SUPERVISED` — `mutation=STRONG`, Blocked Solely on 7 L2 Business Decisions)**:
  - Surfaced exact missing VIP discount threshold (`ASM-002`), VIP free-shipping threshold (`ASM-003`), stacking vs mutually exclusive behavior (`ASM-004`), high-value manual-review threshold (`ASM-005`), 10%-off rounding mode (`ASM-007`), and negative-count/invalid-amount error policy (`ASM-001`, `ASM-006`).
- **Task T3 (`AUTONOMOUS` Robot — 1-Turn Pass@1, Zero Human Stalls)**:
  - Logged all 6 autonomous planner decisions (`ASM-001`..`ASM-006`: return-battery reserve policy, greedy vs ordered zone selection, `cost <= 0` counting, under-reserve failure return) as auditable **`BRAIN_AUTO`** ledger entries while keeping **`clarificationBlocked: false`** so the robot never stalls waiting for a human click inside its `#policy` safety envelope.

> **Honest Trade-Off Disclosure**:
> 1. **Upfront Token Investment**: Infal's full verification + clarification loop consumed `11,155–34,624` tokens per task vs Python's `829–1,687` 1-turn silent pass. Infal intentionally invests cheap, declining LLM inference tokens at build time to eliminate expensive silent production defects and unreviewed high-risk assumptions.
> 2. **Mutation Adequacy Honesty**: Within the 4-turn cap, `T2` achieved `STRONG` mutation adequacy (`0` test blockers), whereas `T1` and `T3` reported `ADEQUATE_WITH_GAPS` (`TEST_COVERAGE_GAPS`). Rather than hiding surviving mutants, Infal surfaces them explicitly in `review.blockerCodes`.

---

## Bridging Existing Ecosystems (Zero Cold-Start Lock-In)

A common concern for any forward-looking language is ecosystem size. Infal `v0.56+` addresses this directly by acting as the **verified AI control plane** over existing libraries rather than forcing rewrites:

- **1-Command Python & Node Wrapping**: `infal caps wrap-py my_lib.py --name mylib` / `infal caps wrap-node` wraps existing Python/JS packages into `infal.mcp.json` tools whose outputs automatically carry Infal's `[UNTRUSTED]` compile-time taint floor ([`examples/06-polyglot-eco-bridge/`](../../examples/06-polyglot-eco-bridge/)).
- **Sandboxed WebAssembly Plugins**: Pure-Rust `wasmi` host (`wasm.call`, `47.8 µs/call`) executes Rust/C/Go Wasm modules in-process with SHA-256 verification, fuel caps, memory caps, and taint enforcement.
- **Reverse Host Embedding (`infal_embed`)**: Ship `.infal` AI skills inside existing C, Python (`ctypes`), or Node.js services via the `infal_embed` shared library (`.dll`/`.so`) with `#policy` and PII firewalls active in-process.

---

## Reproducing All 3 Pillars Locally

```bash
# Pillar 1: 12-Scenario AI-Coding Safety & Governance (requires Infal + Python/mypy/pytest + Node 24 + Go + Rust)
python benchmarks/v057_comparative/run_pillar1_safety.py \
  --infal /path/to/infal \
  --out benchmarks/v057_comparative/results/pillar1_safety.json

# Pillar 2: 4-Workload x 5-Language Bit-Exact Compute Performance
python benchmarks/v057_comparative/run_pillar2_perf.py \
  --infal /path/to/infal \
  --out benchmarks/v057_comparative/results/pillar2_perf.json

# Pillar 3: Live External LLM Blind Clarification Benchmark (supports Claude, GPT, Gemini, DeepSeek, Doubao)
# Example 1: DeepSeek / OpenAI-compatible
export INFAL_BENCH_API_KEY="your-api-key"
export INFAL_BENCH_MODEL="deepseek-chat"
python benchmarks/v057_comparative/run_pillar3_llm_v21.py \
  --infal /path/to/infal \
  --out benchmarks/v057_comparative/results/pillar3_llm_v21.json

# Example 2: Anthropic Claude / OpenAI GPT / Google Gemini (zero external SDK deps)
# ANTHROPIC_API_KEY=... python benchmarks/v057_comparative/run_pillar3_llm_v21.py --provider anthropic --model claude-sonnet-4-5 --infal /path/to/infal --out results/p3_claude.json
# OPENAI_API_KEY=...    python benchmarks/v057_comparative/run_pillar3_llm_v21.py --provider openai    --model gpt-4.1           --base-url https://api.openai.com/v1/chat/completions --infal /path/to/infal --out results/p3_gpt.json
# GEMINI_API_KEY=...    python benchmarks/v057_comparative/run_pillar3_llm_v21.py --provider gemini    --model gemini-2.5-pro    --infal /path/to/infal --out results/p3_gemini.json
```

All scripts are MIT-licensed, self-contained, and write structured JSON output directly to `results/` for independent verification.
