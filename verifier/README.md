# Infal Minimal Auditable TCB Verifier (`verifier/`, MIT Open Source)

> **"Don't trust the AI, and don't even trust the compiler — audit the ~940-line gatekeeper yourself in 15 minutes."**

This standalone, MIT-licensed Rust crate is the **exact compiler-independent Proof-Carrying Bytecode (`.ibc.json`) Admission Verifier** used inside Infal (`infal verify --tcb-audit`, `infal vault`, `infal serve --vault`, `infal studio`, and `infal_embed`).

- **Core verifier**: [`src/proof.rs`](src/proof.rs) (~950 LOC; total standalone `verifier/` admission TCB crate including `types.rs`, `json.rs`, `sha256.rs`, and `stdlib_registry.rs` is ~4,000 LOC)
- **External crate dependencies**: **Only 2** (`ed25519-dalek = "2"`, `getrandom = "0.2"`) — zero compiler, parser, VM, JIT, Tokio, HTTP, SQLite, or LLM crates.
- **Invariants enforced**: **`12`** compiler-independent checks (`TCB-01` through `TCB-12`), including:
  - Lossless typed JSON parsing (`src/json.rs`) rejecting RFC 8259 control bytes `< 0x20` and strict top-level / `proof` schema whitelists (`src/types.rs`).
  - SHA-256 section integrity + canonical lowercase hex strict RFC 8032 Ed25519 signature verification (`verify_strict`).
  - Complete CFG jump/call/closure/exception/watchdog bounds, finite non-negative budgets & hard envelopes (`NaN`/`Inf` blocked), bounded `CAP_CALL` timeouts (`1..=600_000 ms`), and constitution supremacy (`CAP_MANIFEST <= PolicyCap`).
  - **`TCB-12` Compiler-Independent Readonly Effect Soundness**: static CFG reachability across direct calls, `MakeClosure`, conservative `CallIndirect`, and `CallMethod` proving `readonly: true` exports can ONLY reach strict allowlisted read-only capabilities (rejecting `db.exec`, `net.post`, `tx.claim`, `wasm.call`, and opaque third-party plugins even if a compromised compiler sealed and Ed25519-signed the bytecode).

---

## Independent Verification (Run in 60 Seconds)

You do **not** need the Infal compiler or any closed-source binary to verify our gatekeeper or run the full red-team + 10,000-iteration fuzzer:

```bash
cd verifier
cargo test --release -- --nocapture
```

Expected output:
- `5/5` core IR / NIST SHA-256 / Ed25519 unit tests PASS
- **`15/15` explicit red-team attack classes rejected** (`ATK-01`..`ATK-15`, including closure escape, dynamic `CALL_METHOD` escape, and opaque plugin escape)
- **`10,000 / 10,000` adversarial bytecode & signature mutations rejected (`0` panics, `0` bypasses)**

### Audit Any `.ibc.json` Capsule from Source

> **Fail-Closed Policy Default**: `infal-verify` defaults to an empty zero-capability policy unless you pass `--policy <policy.json>` (or explicitly opt into `--allow-declared-caps` for standalone inspection).

```bash
cargo run --release --bin infal-verify -- ../challenges/break-the-gatekeeper/target_refund.ibc.json --policy ../challenges/break-the-gatekeeper/target_policy.json --pubkey ../challenges/break-the-gatekeeper/publisher.pub
```

---

## Security Challenge ("Break the Gatekeeper")

If you can craft an `.ibc.json` package that bypasses any of `TCB-01`..`TCB-12` (or panics `PbcPackage::from_json_str` / `audit_pbc_tcb`), please open a GitHub Security Advisory or Issue in `unfalltable/infal` with your minimal `.ibc.json` reproducer — we will publicly credit you, close the bug in `verifier/`, and permanently add your attack vector to `tests/tcb_soundness_fuzz.rs`.

See [`../docs/TCB_AUDIT_REPORT.md`](../docs/TCB_AUDIT_REPORT.md) for the full threat model and explicit scope boundaries (specifically noting that VM/JIT execution safety is a separate layer beyond the admission TCB).
