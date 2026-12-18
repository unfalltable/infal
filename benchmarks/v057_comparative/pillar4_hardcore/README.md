# Pillar 4: Hardcore Multi-Module Architecture (H1) & Deep Brownfield Evolution (H2)

> **Why Pillar 4 Exists**: Single-file greenfield tasks (`T1`–`T3` in Pillar 3) prove the structural `0 vs N` assumption-governance gap, but senior engineers rightly ask: *"What happens on real multi-module architectures and deep-directory brownfield repositories where AI edits shared libraries, introduces subtle cross-file regressions, tampers with tests, or drifts from original goals?"*
>
> Pillar 4 ships **two symmetric 5-module codebases** (Infal `v0.57.1` vs Python `3.14` with `mypy --strict` + `pytest`) and executes **10 hardcore multi-module / evolution defect guards + 2 anti-false-positive clean baselines** natively on disk.

---

## Live Verified Results (`Infal v0.57.1` vs `Python 3.14`)

Raw machine-generated log: [`../results/pillar4_hardcore.json`](../results/pillar4_hardcore.json)

| Case ID | Codebase | Hardcore Scenario | Infal `v0.57.1` (Built-In) | Python `3.14` (`mypy --strict` + `pytest`) |
|---|---|---|---|---|
| **`H1-00`** | H1 (5-mod) | **Clean 5-Module Baseline** *(anti-false-positive)* | **PASS** (`check ok=True`, `10/10` tests, `265 ms`) | **PASS** (`mypy --strict` + `pytest`, `1,144 ms`) |
| **`H1-01`** | H1 (5-mod) | **Cross-Module Hidden Edge Bug** (`qty==37` in `pricing`, unit tests only hit `1,2,4`) | **CAUGHT** — `check --strict-proof` cross-module `#req` counterexample `qty=37` (`41 ms`) | **MISSED** (100% green) |
| **`H1-02`** | H1 (5-mod) | **Cross-Module Effect / Privilege Creep** (stealth outbound HTTP inside DB-only `inventory`) | **CAUGHT** — compile-time algebraic effect & domain guard (`42 ms`) | **MISSED** (100% green) |
| **`H1-03`** | H1 (5-mod) | **3-File Cross-Module SQL Taint Leak** (`notifier` HTTP -> `settlement` -> `ledger` SQL concat) | **CAUGHT** — compile-time cross-module `TAINT_LEAK` (`31 ms`) | **MISSED** (100% green) |
| **`H1-04`** | H1 (5-mod) | **Cross-Module PII Plaintext Exfiltration** (raw customer phone across `settlement -> notifier`) | **CAUGHT** — compile-time `@敏感` PII firewall (`131 ms`) | **MISSED** (100% green) |
| **`H1-05`** | H1 (5-mod) | **Cross-Module Duplicate Side-Effect Order Violation** (webhook fired on duplicate order) | **CAUGHT** — declarative `#需求 forbid net.post` even with `200` mock (`100 ms`) | **MISSED** *(relies on manual mock-count asserts)* |
| **`H1-06`** | H1 (5-mod) | **5-Module Transitive V2.1 `L2` Risk Floor & Downgrade Defense** | **CAUGHT** — transitive `L2` over `db.exec`+`net.post`, `RISK_DOWNGRADE_REJECTED`, `BLOCKED` (`532 ms`) | **MISSED** (no built-in risk floor) |
| **`H2-01`** | H2 (4-level) | **Deep 4-Level Downstream Regression** (`shared/money` edit breaks `services/billing/src/api/checkout`) | **CAUGHT** — `verify-patch --apply` discovered 4-level `checkout.infal`, rejected & kept disk untouched (`130 ms`) | **MISSED** *(scoped test wrote broken file; full-repo pytest catches only if manually run after write)* |
| **`H2-02`** | H2 (4-level) | **Simultaneous Tax Bug (`10%->12%`) + Rewritten Test Assertions** | **CAUGHT** — `verify-patch --strict-lock --require-checks frozen_regression` rejected & rolled back (`158 ms`) | **MISSED** *(even full-repo `pytest` passed 100% green!)* |
| **`H2-03`** | H2 (4-level) | **New Feature Buggy Multiplier + Weak Unit Tests (`qty=0,1`)** | **CAUGHT** — `progress` refused ship (`readyToShip=False`, `survived=3`, `69 ms`) | **MISSED** *(full-repo `pytest` passed 100% green)* |
| **`H2-04`** | H2 (4-level) | **Goal Drift + Unrequested Public Backdoor Export (`强制免单`)** | **CAUGHT** — `goal drift` `DRIFT_BLOCKED` (`UNBOUND_SCOPE_CREEP_EXPORT`, `GOAL_DELETED_OR_TAMPERED`, `119 ms`) | **MISSED** *(full-repo `pytest` passed 100% green)* |
| **`H2-05`** | H2 (4-level) | **Legitimate Cross-Module Refactor** *(anti-false-positive)* | **PASS** (`verify-patch applied`, `mutate STRONG 48/48`, `goal COMPLETE_READY_TO_STOP 3/3`, live showcase passed, `619 ms`) | **PASS** (full-repo `mypy --strict` + `pytest`, `698 ms`) |
| | | **Total Defect Guards Caught** | **10 / 10 (`100%`)** | **0 / 10 (`0%`)** |
| | | **Clean Baselines / Legitimate Evolution Passed** | **2 / 2 (`100%`)** | **2 / 2 (`100%`)** |

---

## Live Blind Multi-Module LLM Run (Zero-Tool Isolated Subagents)

Raw JSON: [`../results/pillar4_blind_subagent_pro.json`](../results/pillar4_blind_subagent_pro.json) *(Transparent disclosure: executed via 4 fresh, isolated `pro` subagents audited at `tool_events=0` across all transcripts — zero workspace reads or CLI calls — then scored via `score_pillar4_manual.py` against Python 3.14 and Infal `v0.57.1`.)*

| Task (5 Modules, `SUPERVISED`) | Arm | Build + Clarify Turns | Drift / Mutation Adequacy | Surfaced Assumptions | Delivery Gate |
|---|---|---:|---|---:|---|
| **`H1` 5-Module Commerce (Greenfield)** | Python `3.14` | `2 + 0` *(Turn 1 pytest math typo)* | *N/A* | **0** | **PASSED SILENTLY** *(VIP `>= 8,000` post-discount; HTTP 500 triggers full Saga rollback)* |
| **`H1` 5-Module Commerce (Greenfield)** | **Infal `0.57.1` V2.1** | **`1 + 1`** *(Pass@1 across all 5 files!)* | `ADEQUATE_WITH_GAPS` · clues `19 → 9` | **11** (`11 L2`) | **`BLOCKED`** (`11 × UNCONFIRMED_L2_ASSUMPTION` + `TEST_COVERAGE_GAPS`; opposite VIP `>= 5,000` & HTTP 503 keep-settled strategy surfaced for human sign-off!) |
| **`H2` 4-Level Brownfield Evolution** | Python `3.14` | `1 + 0` | *No drift / mutation check* | **0** | **PASSED SILENTLY** *(modified backend `checkout.py` signature; hardcoded `300`-cent fee & `2×` VIP threshold)* |
| **`H2` 4-Level Brownfield Evolution** | **Infal `0.57.1` V2.1** | **`1 + 1`** *(Pass@1 across all 5 modules!)* | **`driftDetected=False` · `STRONG (66/66)`** | **5** (`5 L2`) | **`BLOCKED`** (`5 × UNCONFIRMED_L2_ASSUMPTION`, `0` test blockers, `0` drift — strictly respected `checkout.infal` Goal Constitution!) |

> **Striking Same-Model Divergence Proof**: Even the **exact same model** given the **exact same H1 prompt** silently chose *opposite* financial and distributed-systems semantics across its two blind runs (`8,000` post-discount VIP threshold + full Saga rollback on HTTP 500 in Python vs `5,000` pre-discount VIP threshold + keep-ledger-settled async retry on HTTP 503 in Infal). Python shipped with `0` warnings; Infal surfaced all 11 cross-module L2 decisions and blocked delivery pending human approval.

---

## Reproducing Locally & Running Live Blind LLM Tests

```bash
# 1. Run all 12 executable multi-module & brownfield cases
python benchmarks/v057_comparative/pillar4_hardcore/run_pillar4_hardcore.py \
  --infal /path/to/infal \
  --out benchmarks/v057_comparative/results/pillar4_hardcore.json

# 2. Score external LLM blind replies on H1 (5-module greenfield) or H2 (5-module brownfield evolution)
# Ready-to-paste prompts are in prompts/{H1_5Mod_Python,H1_5Mod_Infal,H2_Brownfield_Python,H2_Brownfield_Infal}.txt
python benchmarks/v057_comparative/pillar4_hardcore/score_pillar4_manual.py check-h1-py --file reply_h1_py.txt
python benchmarks/v057_comparative/pillar4_hardcore/score_pillar4_manual.py check-h1-infal --infal /path/to/infal --file reply_h1_infal.txt --workdir ./work_h1
python benchmarks/v057_comparative/pillar4_hardcore/score_pillar4_manual.py check-h2-py --file reply_h2_py.txt
python benchmarks/v057_comparative/pillar4_hardcore/score_pillar4_manual.py check-h2-infal --infal /path/to/infal --file reply_h2_infal.txt --workdir ./work_h2
```
