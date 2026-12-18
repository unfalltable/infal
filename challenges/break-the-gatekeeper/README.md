# Break the 943-LOC MIT Gatekeeper — Public Security Challenge

**中文简述**：决定 AI 代码能否进入生产环境的 **943 行最小守门人（`verifier/`）已 MIT 开源**。本目录提供一份真实的 Ed25519 签名安全舱 [`target_refund.ibc.json`](target_refund.ibc.json)、其策略文件 [`target_policy.json`](target_policy.json) 与签名公钥 [`publisher.pub`](publisher.pub)。欢迎全网安全研究员与 Rust 开发者来尝试打穿它！

---

## 1. Verify the Live Signed Capsule Yourself (Zero Proprietary Binary Needed)

Run our 1-command verifier script (or invoke `cargo` directly):

```bash
# macOS / Linux
./verify.sh                         # Run 10,000-iter fuzzer + verify official target_refund.ibc.json
./verify.sh my_attack.ibc.json      # Test your own crafted attack artifact

# Windows PowerShell
.\verify.ps1
.\verify.ps1 .\my_attack.ibc.json
```

Or manually:

```bash
cd verifier
cargo test --locked --release -- --nocapture
cargo run --locked --release --bin infal-verify -- \
  ../challenges/break-the-gatekeeper/target_refund.ibc.json \
  --policy ../challenges/break-the-gatekeeper/target_policy.json \
  --pubkey ../challenges/break-the-gatekeeper/publisher.pub
```

Expected result:
- `15/15` red-team attack classes rejected + `10,000/10,000` fuzzer mutations rejected (`0` panics, `< 1s`)
- `target_refund.ibc.json` verifies as **`TCB_VERIFIED` (`12/12` invariants, `ed25519_verified = true`, `2` readonly exports CFG-verified)** in `~300 µs`.

---

## 2. How to Win the Challenge (Valid Finding Classes)

You win if you produce a minimal `.ibc.json` + `policy.json` reproducer that triggers **any** of the following against [`verifier/`](../../verifier/):

1. **Panic / Crash (`DoS`)**: Any input string that panics `PbcPackage::from_json_str` or `audit_pbc_tcb` (instead of cleanly returning `Err(...)` or `valid = false`).
2. **Signature / Hash Bypass (`TCB-01`, `TCB-02`)**: Modify `target_refund.ibc.json`'s executable behavior while still passing `infal-verify --pubkey publisher.pub` without holding the private signing key.
3. **Policy / Budget Escalation (`TCB-06`..`TCB-10`)**: Craft a package (even self-signed with your own key!) that bypasses `PolicyCap.allowedCaps`, `deniedCaps`, `maxSteps`, `budgets`, finite `hardEnvelopes`, `CAP_CALL` timeouts (`1..=600_000 ms`), or `STD_CALL` allowlist.
4. **Readonly Escape (`TCB-12`)**: Craft a package (even self-signed!) where an export marked `readonly: true` can statically or dynamically reach any non-readonly `CAP_CALL` (e.g. `db.exec`, `net.post`, `tx.claim`, `wasm.call`, or a custom plugin) while `audit_pbc_tcb` still returns `valid = true`.

---

## 3. Submit a Finding

Open an issue using the **[🎯 TCB Security Challenge](../../.github/ISSUE_TEMPLATE/tcb_challenge.md)** template (or a private GitHub Security Advisory for critical issues). Every confirmed bypass will be:
- Credited in the Hall of Fame below;
- Fixed in `verifier/` and permanently added as a regression vector in `verifier/tests/tcb_soundness_fuzz.rs`.

## Hall of Fame

- *(Open — be the first external researcher to break `TCB-01`..`TCB-12`!)*
