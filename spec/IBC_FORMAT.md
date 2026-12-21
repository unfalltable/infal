# Infal Proof-Carrying Bytecode (`.ibc.json`) & `PolicyCap` Formal Wire Specification

**License**: MIT (`../LICENSE-MIT`)  
**Reference Implementation**: [`../verifier/`](../verifier/README.md) (`infal-ir`, `943 LOC` `proof.rs`)  
**Format Version**: `1.0` (Infal `v0.58.0`)

This document specifies the exact, compiler-independent wire format for Infal `.ibc.json` Proof-Carrying Bytecode artifacts so any third-party auditor or clean-room implementation (in Rust, Go, Python, or Zig) can verify an Infal artifact independently of the compiler.

---

## 1. Lossless Typed JSON & Canonical Encoding

1. **Strict RFC 8259 Parsing (`verifier/src/json.rs`)**:
   - Raw unescaped control bytes `< 0x20` inside JSON string literals MUST be rejected.
   - Maximum nesting depth is bounded (`<= 128`) to prevent stack exhaustion.
   - Numeric literals preserve the distinction between exact signed 64-bit integers (`Int`) and floating-point values (`Number`) so SHA-256 sealing is immune to `1` vs `1.0` normalization drift.
2. **Typed JSON Serialization (`to_typed_json`)**:
   - Object keys are emitted in exact document order; strings use canonical RFC 8259 escapes; `Int` values serialize without `.0`; finite `Number` values serialize cleanly.
   - Duplicate keys inside top-level `.ibc.json` or `proof` objects MUST be rejected (`verifier/src/types.rs`).
   - Unknown top-level keys or unknown `proof` keys MUST be rejected (strict schema whitelists).

---

## 2. Top-Level `.ibc.json` Schema Whitelist

Only the following top-level keys are permitted:

| Key | Required | Type | Description |
|---|---|---|---|
| `version` | Yes | `string` (non-empty) | Wire format version (`"1.0"`). |
| `skillId` | Yes | `string` (non-empty) | Unique capsule identifier. |
| `skillVersion` | Optional | `string` | Semantic capsule version (defaults to `"0.0.0"`). |
| `compilerModelHash` | Optional | `string` | Provenance identifier of compiler/model (untrusted for safety). |
| `manifest` | Yes | `object` | Capability manifest (`requiredCaps`, `declaredBudgets`, `maxSteps`, optional `memoryLimitBytes`). |
| `invariants` | Optional | `array` | Sealed invariant table (`[]` if empty). |
| `exports` | Yes | `array` | Exported entrypoints (`name`, `entryPc`, `params`, `requiredParams`, `readonly`, `sensitiveParams`, etc.). |
| `fnSymbols` | Optional | `array` | Debug/profile PC→name table. |
| `methodTable` | Optional | `array` | Trait/struct dispatch table (`[{"key": "Type::method", "targetPc": N, "params": [...]}]`). Non-array or malformed entries MUST be rejected. |
| `fnEffects` | Optional | `array` | Per-function effect/budget/timeout descriptors. |
| `code` | Yes | `array` | Ordered SafeIR instruction list (`1..=1_000_000` instructions, at least one `HALT`). |
| `proof` | Yes | `object` | Cryptographic section hashes, `certificateHash`, and optional Ed25519 signature pair. |

---

## 3. Cryptographic Sealing & Ed25519 Signature Domain (`TCB-01`, `TCB-02`)

1. **Section SHA-256 Digests** (lowercase 64-char hex):
   - `codeSha256 = SHA256(to_typed_json(code))`
   - `manifestSha256 = SHA256(to_typed_json(manifest))`
   - `invariantsSha256 = SHA256(to_typed_json(invariants))`
   - `exportsSha256 = SHA256(to_typed_json(exports))`
   - If `methodTable` is present: `methodTableSha256 = SHA256(to_typed_json(methodTable))` (both present or both absent).
   - If `fnEffects` is present: `fnEffectsSha256 = SHA256(to_typed_json(fnEffects))` (both present or both absent).
2. **Certificate Hash**:
   - `certificateHash = SHA256(to_compact_json(cert_object))` where `cert_object` binds `version`, `skillId`, `skillVersion`, `compilerModelHash`, all section hashes above, and `staticChecksPassed`.
3. **Ed25519 Publisher Signature (`TCB-02`)**:
   - Domain-separated message: UTF-8 bytes of `"infal-pbc-v1:" + certificateHash.trim()`.
   - `publisherKey` MUST be **exactly 64 canonical lowercase hex characters** (`0-9a-f`).
   - `publisherSignature` MUST be **exactly 128 canonical lowercase hex characters** (`0-9a-f`).
   - Verified via strict RFC 8032 Ed25519 (`VerifyingKey::verify_strict`, rejecting malleable / small-order signatures).
   - When `policy.trustedPublishers` is non-empty, the package MUST be signed and `publisherKey` MUST match an entry in `trustedPublishers`.

---

## 4. The 12 Mandatory Compiler-Independent TCB Invariants

Every conforming admission verifier MUST enforce `TCB-01`..`TCB-12` (reference implementation: [`../verifier/src/proof.rs`](../verifier/src/proof.rs)):

1. **`TCB-01`**: Cryptographic SHA-256 integrity across all sealed sections and `certificateHash`.
2. **`TCB-02`**: Canonical lowercase hex strict Ed25519 signature & `trustedPublishers` root-of-trust pinning.
3. **`TCB-03`**: Non-empty package identity (`version`, `skillId`), bounded instruction count (`1..=1_000_000`), and mandatory `HALT`.
4. **`TCB-04`**: Complete PC bounds across `Jmp`, `JmpIf`, `JmpIfNot`, `Call`, `MakeClosure`, `ParExec`, `TryBegin`, `DeferPush`, `TxCompensate`, `TxCompensateNext`, `WatchSet`, `FailsafeSet`, `exports`, `methodTable`, and `fnEffects`.
5. **`TCB-05`**: Anti-trivial-self-loop (`Jmp.target != pc`, `TryBegin.catch_pc != pc`) & `ParExec` task bounds (`1..=1_024`) + capture/arity matching.
6. **`TCB-06`**: Numeric finiteness & non-negativity (`.is_finite() && >= 0.0`) on all `BudgetCharge`, `WatchSet.threshold`, `EmitTelemetry.value`, `declaredBudgets`, `policy.budgets`, and `hardEnvelopes` (blocks IEEE-754 `NaN`/`Inf` bypasses).
7. **`TCB-07`**: `manifest.maxSteps > 0`, `manifest.maxSteps <= policy.budgets["cpu_steps"]`, and `declaredBudgets[k] <= policy.budgets[k]`.
8. **`TCB-08`**: Constitution Supremacy (`CAP_MANIFEST <= PolicyCap`) plus per-instruction `CAP_CALL` validation against `allowedCaps` & `deniedCaps` and canonical non-whitespace capability names.
9. **`TCB-09`**: Mandatory bounded timeout (`1..=600_000 ms`) on every `CAP_CALL`.
10. **`TCB-10`**: Strict `stdlib_registry` allowlist on every `STD_CALL`.
11. **`TCB-11`**: Export uniqueness, parameter uniqueness, and `requiredParams <= params.len()`.
12. **`TCB-12`**: Compiler-independent readonly CFG reachability across direct calls, `MakeClosure`, conservative `CallIndirect`, `CallMethod`, exception/defer/tx/watch/failsafe/par targets: every `readonly: true` export MUST ONLY reach capabilities in the strict `is_readonly_safe_capability` allowlist (blocking `db.exec`, `net.post`, `tx.claim`, `wasm.call`, `ffi.call`, and opaque external plugins even under a valid Ed25519 signature).
