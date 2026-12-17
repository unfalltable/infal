# Infal `v0.57.0` — Head-to-Head Comparative Benchmark Suite

**English** | **[简体中文](REPORT.zh-CN.md)**

> **Core Thesis**: Mainstream programming languages (Python, TypeScript, Go, Rust) were designed assuming a *human engineer* reads requirements, writes meaningful tests, respects boundaries, and asks stakeholders before shipping risky assumptions. When **AI agents** author, refactor, and operate software autonomously, the failure mode shifts: syntax errors are rare, while **green-test silent defects, weak self-tests, taint leaks, scope drift, and silently hardcoded high-risk business assumptions** become the primary risk.
>
> This reproducible benchmark suite evaluates **Infal `v0.57.0` (V2.1)** head-to-head against **Python `3.14.7` (`mypy --strict` + `pytest`)**, **TypeScript / Node.js `24.19.0` (V8)**, **Go `1.27.4`**, and **Rust `1.100.1` (`rustc -O`)** across three independent pillars:
> 1. **Pillar 1**: 12 executable AI-coding safety & governance failure scenarios
> 2. **Pillar 2**: 4 bit-exact compute performance workloads across all 5 languages
> 3. **Pillar 3**: Live external LLM (`deepseek-chat`) blind benchmark on 3 ambiguous real-world requirements

---

## Executive Summary

| Benchmark Pillar | Infal `0.57.0` (`15.36 MB` single binary) | Python `3.14` (`mypy --strict` + `pytest`) | TypeScript (`Node 24`) | Go `1.27` (`go vet` + `go test`) | Rust `1.100` (`rustc -O`) |
|---|---:|---:|---:|---:|---:|
| **Pillar 1: Built-in AI-Coding Safety & Governance** (12 executable scenarios) | **12 / 12 (`100%`)** | 0 / 12 (`0%`) | 0 / 12 (`0%`) | 0 / 12 (`0%`) | 0 / 12 (`0%`) |
| **Pillar 2: `W1_SENSOR_200K`** (200k points, median) | **1.055 ms** (`10.08×` vs Py) | 10.639 ms | 0.998 ms | 0.115 ms | 0.094 ms |
| **Pillar 2: `W2_JOBS_32K`** (32k multi-slice, median) | **0.370 ms** (`14.39×` vs Py, **`1.08×` vs V8**) | 5.325 ms | 0.399 ms | 0.189 ms | 0.034 ms |
| **Pillar 2: `W3_ORDERS_8K`** (8k `List<Map>`, median) | **0.458 ms** (`3.09×` vs Py) | 1.413 ms | 0.021 ms | 0.011 ms | 0.007 ms |
| **Pillar 2: `W4_PATROL_DP_9`** (9-target DP, non-JIT FastVM) | 8.407 ms (`0.33×` vs Py) | 2.774 ms | 0.254 ms | 0.152 ms | 0.026 ms |
| **Pillar 3: Live `deepseek-chat` Blind Run** (3 ambiguous specs) | **3/3 pass · 19 assumptions surfaced · 2/2 `SUPERVISED` blocked · 0 `AUTONOMOUS` stalls** | 3/3 pass · **0** assumptions surfaced · **0/2** risky deliveries blocked | — | — | — |

### Key Takeaways

1. **Zero-Config Built-In AI Governance (`12/12` vs `0/12`)**: Across 12 concrete AI-coding failure modes — from weak tests that pass 100% unit assertions (`S01`) and hidden interior edge bugs (`S02`) to compile-time SQL/PII taint leaks (`S03`–`S04`), path-traversal escape (`S06`), infinite-loop CPU DoS (`S07`), simultaneous code+test tampering (`S08`), scope drift (`S09`), and V2.1 static risk-downgrade / forged-approval defenses (`S10`–`S12`) — Infal's single binary catches **12/12** natively, whereas standard toolchains in Python, TypeScript, Go, and Rust catch **0/12** out of the box.
2. **JIT-Compiled Compute Faster Than Python and Competitive With V8 — Inside a Capability Sandbox**: On Cranelift JIT-eligible numeric, multi-slice, and columnar record workloads (`W1`–`W3`), Infal runs **`3.09×` to `14.39×` faster than Python 3.14** and **beats Node.js 24 V8 on `W2_JOBS_32K` (`1.08×`)** while maintaining bit-exact parity and deterministic step/capability bounds. We also openly report `W4_PATROL_DP_9` (`8.407 ms`), which currently runs on the interpreted FastVM path.
3. **Real Host-LLM Collaborative Clarification Without Bundling a Local Model**: On 3 genuinely ambiguous requirements given blindly to `deepseek-chat`, Python `mypy --strict + pytest` passed 3/3 in 1 turn while surfacing **0** implicit business assumptions — silently shipping hardcoded refund windows, VIP thresholds, and payout semantics. Infal `v0.57.0` V2.1 compiled and passed **3/3** (achieving `STRONG` mutation adequacy on `T2` and **1-turn Pass@1** on `T3`), proactively surfaced **19 concrete business assumptions** (`17 L2 + 1 L1 + 1 L0`), resolved `2/2` compiler static AST clues, blocked **`2/2` `SUPERVISED`** tasks for human sign-off on unconfirmed `L2` decisions, and allowed **`1/1` `AUTONOMOUS`** robot task to proceed with **zero human stalls** (`BRAIN_AUTO`).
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
- [`results/pillar3_llm_v21.json`](results/pillar3_llm_v21.json)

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

| Workload (Verified Checksum) | Infal `0.57.0` (JIT Tier) | Python `3.14.7` | Node.js `24.19` (V8) | Go `1.27.4` | Rust `1.100` (`-O`) | Infal vs Python | Infal vs Node V8 |
|---|---:|---:|---:|---:|---:|---:|---:|
| **`W1_SENSOR_200K`** 200k-point scan (`71323001314`) | **1.055 ms** *(P95 1.185 · `Int64Slice`)* | 10.639 ms *(P95 12.974)* | 0.998 ms *(P95 1.089)* | 0.115 ms *(P95 0.175)* | 0.094 ms *(P95 0.126)* | **10.08× faster** | `0.95×` (near parity) |
| **`W2_JOBS_32K`** 32,768 multi-slice audit (`1078047072`) | **0.370 ms** *(P95 0.438 · `Int64MultiSlice`)* | 5.325 ms *(P95 7.509)* | 0.399 ms *(P95 0.463)* | 0.189 ms *(P95 0.215)* | 0.034 ms *(P95 0.066)* | **14.39× faster** | **1.08× faster** |
| **`W3_ORDERS_8K`** 8,000 `List<Map>` rows (`5600:800:800:800:200000:25120000`) | **0.458 ms** *(P95 0.530 · `Int64MultiSliceRecord`)* | 1.413 ms *(P95 1.605)* | 0.021 ms *(P95 0.054)* | 0.011 ms *(P95 0.017)* | 0.007 ms *(P95 0.008)* | **3.09× faster** | `0.05×` |
| **`W4_PATROL_DP_9`** 9-target subset DP (`90021`) | 8.407 ms *(P95 12.195 · `FastVM interpreted`)* | 2.774 ms *(P95 3.143)* | 0.254 ms *(P95 0.375)* | 0.152 ms *(P95 0.185)* | 0.026 ms *(P95 0.034)* | `0.33×` (non-JIT) | `0.03×` |

### Objective Performance Interpretation
- **Strong JIT Tier (`W1`–`W3`)**: On numerical, multi-slice, and columnar record-list workloads, Infal's Cranelift JIT achieves **`3.09×`–`14.39×` speedups over Python 3.14** and **matches or beats Node.js 24 V8** on `W1_SENSOR_200K` (`1.055 ms` vs `0.998 ms`) and `W2_JOBS_32K` (`0.370 ms` vs `0.399 ms`) — while retaining deterministic resource accounting and capability sandboxing inside a `15.36 MB` binary.
- **Explicit Boundaries (`W3` V8/AOT & `W4` FastVM)**: Ahead-of-time native compilers (`Go`, `Rust`) remain significantly faster on pure CPU micro-kernels (`5×`–`60×`), and V8's mature hidden-class JIT excels on small object arrays (`W3`). On `W4_PATROL_DP_9`, nested mutable list-indexing inside bitmask DP currently falls back to `FastVM (interpreted)` (`8.407 ms`), which is why we include it directly in the table as a transparent baseline for future JIT widening rather than cherry-picking JIT-only kernels.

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

# Pillar 3: Live External LLM Blind Clarification Benchmark (uses your own OpenAI-compatible API key)
export INFAL_BENCH_API_KEY="your-api-key"
export INFAL_BENCH_BASE_URL="https://api.deepseek.com/chat/completions"
export INFAL_BENCH_MODEL="deepseek-chat"
python benchmarks/v057_comparative/run_pillar3_llm_v21.py \
  --infal /path/to/infal \
  --out benchmarks/v057_comparative/results/pillar3_llm_v21.json
```

All scripts are MIT-licensed, self-contained, and write structured JSON output directly to `results/` for independent verification.
