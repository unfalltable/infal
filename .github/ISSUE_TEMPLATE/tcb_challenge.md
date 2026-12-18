---
name: "🎯 TCB Security Challenge Submission"
about: "Report a verified bypass or panic in the 943-LOC MIT verifier (`verifier/`)"
title: "[TCB-CHALLENGE] "
labels: ["security", "tcb-challenge"]
---

### Invariant Targeted
- [ ] Panic / Crash in `PbcPackage::from_json_str` or `audit_pbc_tcb`
- [ ] `TCB-01` / `TCB-02` (SHA-256 / Ed25519 signature bypass)
- [ ] `TCB-03`..`TCB-05` (PC bounds / loop / concurrency bounds)
- [ ] `TCB-06`..`TCB-10` (Budget / `NaN` / Constitution / Timeout / StdCall bypass)
- [ ] `TCB-11` / `TCB-12` (Export integrity / Readonly CFG escape)

### Minimal `.ibc.json` & `policy.json` Reproducer
```json
// Paste minimal reproducer or attach file
```

### Exact Command & Output
```bash
cd verifier
cargo run --locked --release --bin infal-verify -- ...
```

### Credit Handle (for Hall of Fame)
`@your-github-handle`
