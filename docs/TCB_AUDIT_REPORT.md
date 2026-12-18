# Infal Minimal Auditable TCB Verifier — Architecture & Soundness Audit Report

**Open-Source MIT Crate**: [`verifier/`](../verifier/README.md) (`infal-ir::proof` + strict `.ibc.json` decoder + standalone `infal-verify` binary)
**Core Verifier Size**: **943 LOC** (`verifier/src/proof.rs`)
**External Crate Dependencies**: **`2`** (`ed25519-dalek = "2"`, `getrandom = "0.2"`) — zero compiler, parser, VM, JIT, Tokio, HTTP, SQLite, or LLM dependencies.

---

## 1. Why an Open-Source Minimal TCB Matters ("Don't Trust the Compiler — Audit the Gatekeeper")

A legitimate engineering critique of any AI-assisted runtime is: *if the compiler itself is large or closed-source during preview, why should production teams trust its compile-time safety claims?*

Following proof-carrying code and minimal-kernel verifier principles (such as Lean 4's kernel separation), Infal separates **untrusted code generation & compilation** from a **small, MIT open-source, compiler-independent Trusted Computing Base (TCB) bytecode verifier** (`verifier/`) invoked on every `.ibc.json` load (`infal verify --tcb-audit`, `infal vault`, `infal serve --vault`, `infal studio`, and `infal_embed_load_pbc`/`load_vault`):

- **Outside the Admission Verifier TCB (Untrusted for Bytecode Admission)**:
  - Host LLMs (Claude / GPT / Gemini / DeepSeek)
  - Controlled-NL Parser, Requirement Elaborator, Optimizer, Codegen (`infal-compiler`)
  - Mutation & Studio UI layers (`infal-lsp`, `infal-cli`)
- **Inside the Open-Source Minimal Bytecode Admission TCB ([`verifier/`](../verifier/))**:
  - Lossless typed JSON parser (`src/json.rs`, RFC 8259 control-byte `< 0x20` rejection & nesting depth limit)
  - Strict `.ibc.json` schema decoder (`src/types.rs`, top-level & `proof` key whitelists, duplicate-key rejection, strict `methodTable` array schema validation)
  - Pure-Rust SHA-256 & strict canonical-lowercase-hex RFC 8032 Ed25519 verifier + 12-invariant bytecode/policy verifier (`src/proof.rs`, 943 LOC)
- **Runtime Execution Layer (Separate Boundary)**:
  - Bytecode VM (`infal-vm`) + Cranelift JIT dispatch (`infal-jit`) + capability plugin boundary (`infal-serve` / `infal-embed`). A bug in the VM or JIT can still affect execution safety; this open-source crate proves **bytecode admission soundness** specifically.

---

## 2. The 12 Compiler-Independent TCB Invariants

Running `cd verifier && cargo test --release -- --nocapture` or `infal verify <artifact.ibc.json> --tcb-audit [--pubkey <pub>]` enforces all 12 invariants independently of the compiler:

| ID | Invariant Enforced |
|---|---|
| `TCB-01` | Cryptographic SHA-256 integrity of `code`, `manifest`, `invariants`, `exports`, `methodTable`, `fnEffects`, and `certificateHash` (lossless typed JSON distinguishing `Int` vs `Float`) |
| `TCB-02` | Strict canonical-lowercase-hex RFC 8032 Ed25519 signature verification (`verify_strict`, malleability-resistant) & `policy.trustedPublishers` root-of-trust pinning |
| `TCB-03` | Package identity (`version`, `skillId`) & instruction count bounds (`1..=1_000_000`, mandatory `HALT`) |
| `TCB-04` | Complete control-flow PC bounds across all jump/call/handler opcodes (`Jmp`, `JmpIf`, `JmpIfNot`, `Call`, `MakeClosure`, `ParExec`, `TryBegin`, `DeferPush`, `TxCompensate`, `TxCompensateNext`, `WatchSet`, `FailsafeSet`, `exports`, `methodTable`, `fnEffects`) |
| `TCB-05` | Anti-trivial-self-loop (`Jmp.target != pc`, `TryBegin.catch_pc != pc`) & concurrency task-count/arity sanity (`ParExec` tasks in `1..=1_024`) |
| `TCB-06` | Numeric finiteness & non-negativity across all `BudgetCharge`, `WatchSet.threshold`, `EmitTelemetry.value`, `declaredBudgets`, `policy.budgets`, and `hardEnvelopes` (blocks `NaN`, `+Inf`, `-Inf`, negative budgets) |
| `TCB-07` | Manifest `maxSteps > 0` and `maxSteps <= policy.budgets["cpu_steps"]` + `declaredBudgets[k] <= policy.budgets[k]` supremacy |
| `TCB-08` | Constitution Supremacy (`CAP_MANIFEST <= policy.cap`) plus defense-in-depth per-instruction `CAP_CALL` validation against `allowedCaps` & `deniedCaps` and non-whitespace canonical names |
| `TCB-09` | Mandatory bounded timeout (`1..=600_000 ms`) on every `CAP_CALL` |
| `TCB-10` | Strict `stdlib_registry` whitelist on every `STD_CALL` |
| `TCB-11` | Export table integrity (non-empty unique export names, unique param names, `requiredParams <= params.len()`) |
| `TCB-12` | **Compiler-Independent Readonly Effect Soundness (Strict Allowlist + Indirect Calls)**: static CFG reachability walk from every `readonly == true` export across direct `Call`, `MakeClosure`, conservative `CallIndirect`, `CallMethod`, exception/defer/tx/watch/failsafe/par targets proves **ONLY strict allowlisted read-only capabilities** are reachable — rejecting `db.exec`, `net.post`, `tx.claim`, `wasm.call`, and any opaque third-party plugin (e.g. `payment.charge`) even if a compromised compiler sealed & signed a bogus `readonly` flag |

---

## 3. Real Soundness Gaps Found & Closed During Self-Audit & Fuzzing

Rather than claiming perfection, we explicitly disclose **12 concrete gaps** discovered and closed during line-by-line review and adversarial fuzzing of `infal-ir`:

1. **`NaN` / `Inf` budget & threshold bypass** (`f64::NAN < 0.0` and `f64::NAN > max` both evaluate to `false` in IEEE-754): closed via explicit `.is_finite()` checks across all budgets, telemetry, watch rules, and hard envelopes.
2. **`maxSteps` omission bypass**: closed by enforcing `maxSteps > 0` and `maxSteps <= policy.budgets["cpu_steps"]`.
3. **Unchecked `TxCompensateNext { after_rollback_pc }` jump target**: closed in `TCB-04`.
4. **Excessive `CAP_CALL` timeout & whitespace-padded capability names**: closed via `1..=600_000 ms` bound and canonical checks.
5. **Missing compiler-independent readonly effect check**: closed via static CFG reachability proof (`TCB-12`).
6. **Missing duplicate export / arity / self-loop / DoS instruction-count caps**: closed via `TCB-03`, `TCB-05`, `TCB-11`.
7. **RFC 8259 unescaped control bytes `< 0x20` in JSON strings** *(caught on fuzzer iter #92)*: closed in `src/json.rs`.
8. **Unknown / duplicate top-level `.ibc.json` & `proof` keys** *(caught on fuzzer iter #92)*: closed via strict schema key whitelists in `src/types.rs`.
9. **Indirect closure (`MakeClosure` + `CallIndirect`) & dynamic `CallMethod` readonly escape**: closed in `TCB-12` via closure target tracking, conservative `CallIndirect` over-approximation, and `methodTable` suffix matching.
10. **Leaky denylist on `readonly` capabilities (opaque plugins & `wasm.call`)**: replaced the 16-item denylist with a **strict read-only capability allowlist** (`is_readonly_safe_capability`).
11. **Silent ignore of malformed non-array `methodTable` JSON**: closed in `PbcPackage::from_json` (`src/types.rs`).
12. **Hex-casing malleability in `publisherKey` / `publisherSignature`** *(caught on fuzzer iter #2168)*: closed by enforcing canonical lowercase hex (`0-9a-f`) in `verify_publisher_signature`.

---

## 4. Reproducible Adversarial Verification (`cd verifier && cargo test --release -- --nocapture`)

Anyone can independently verify these numbers directly from the MIT-licensed `verifier/` directory in `< 1 second`:

- **Core IR & Crypto (`5/5` PASS)**: NIST SHA-256 vectors, taint parser, spec catalog zero-drift, and Ed25519 signing/trust-store checks.
- **Baseline Anti-False-Positive (`tcb_1`)**: Valid Ed25519-signed `.ibc.json` passes `12/12` invariants (`ed25519_verified = true`).
- **`15/15` Explicit Red-Team Attack Classes (`tcb_2`)**: **15/15 (`100%`) rejected**, including `ATK-12` (direct readonly `db.exec`), `ATK-13` (closure + `CallIndirect` readonly escape), `ATK-14` (`CallMethod` dynamic dispatch readonly escape), and `ATK-15` (opaque third-party plugin `payment.charge` & `wasm.call` readonly escape).
- **`10,000`-Iteration Deterministic Adversarial Bytecode & Signature Fuzzer (`tcb_3`)**:
  - **`10,000 / 10,000` (`100%`) malicious mutations rejected** (`parse_rejected = 762`, `verify_rejected = 9,238`), **`0` panics**, **`0` bypasses** (`0.57s` release).
  - Runs continuously in CI across all 4 release platforms (`windows-x86_64`, `linux-x86_64`, `linux-arm64`, `macos-arm64`).

---

## 5. Honest Remaining Limitations (What This Crate Does NOT Prove)

- **Not yet externally audited by a commercial third-party security firm**: although `verifier/` is now 100% MIT open-source for public inspection and red-teaming, we have not yet commissioned a paid third-party audit report.
- **VM & Cranelift JIT execution layer is outside `verifier/`**: `infal-vm` and `infal-jit` remain larger than the 943-LOC admission TCB; memory safety relies on Rust's safe abstractions (and Cranelift's codegen for JIT-eligible pure numeric loops, which can always be disabled via `--no-jit`).
- **Conservative `CallIndirect` over-approximation**: if a single `.ibc.json` module mixes BOTH a mutating closure AND a `readonly` export executing `CallIndirect`, `TCB-12` conservatively rejects to preserve soundness (separate mutating closures from `readonly` exports).
