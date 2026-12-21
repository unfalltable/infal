# Infal Open Specifications (`spec/`, MIT Open Source)

All files in this directory are licensed under **MIT** ([`../LICENSE-MIT`](../LICENSE-MIT)) as part of Infal's [Minimal-Kernel Open-Core Architecture](../OPEN_CORE.md).

| File | Description |
|---|---|
| [`IBC_FORMAT.md`](IBC_FORMAT.md) | Formal compiler-independent wire specification for `.ibc.json` Proof-Carrying Bytecode, `PolicyCap` constitution checks, Ed25519 signing domain, and all 12 TCB invariants (`TCB-01`..`TCB-12`). |
| [`infal-spec.json`](infal-spec.json) | Machine-readable single-source-of-truth specification generated directly via `infal spec --json` (types, operators, stdlib functions, capability contracts, diagnostics, and concurrency model). |
| [`infal-nl-spec.json`](infal-nl-spec.json) | Machine-readable 4-language Full-Sentence Controlled Natural Language grammar & action catalog generated via `infal spec --nl --json`. |

## Reference Open-Source Verifier

See [`../verifier/`](../verifier/README.md) for the **943-LOC MIT Rust reference implementation** of `IBC_FORMAT.md` (`ed25519-dalek` + `getrandom` only; `cd verifier && cargo test --release`).
