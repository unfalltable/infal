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
