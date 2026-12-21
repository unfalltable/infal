# Infal Minimal-Kernel Open-Core Architecture (`OPEN_CORE.md`)

**English** | **中文说明见文末**

Infal follows a **Minimal-Kernel Open-Core** model designed around one simple security principle:

> **The gatekeeper that decides whether AI-authored bytecode is allowed into production — plus its wire specification, SDKs, and benchmarks — MUST be small, compiler-independent, and 100% MIT open-source so anyone can audit it in 15 minutes.**

---

## 1. Exact Open-Source vs. Proprietary Boundary

| Layer / Component | Path / Artifact | License | Why |
|---|---|---|---|
| **Minimal Auditable TCB Verifier** (`infal-ir`, `943 LOC` `proof.rs`, `infal-verify` CLI, `15/15` red-team + `10,000`-iter fuzzer) | [`verifier/`](verifier/README.md) | **MIT Open Source** ([`LICENSE-MIT`](LICENSE-MIT)) | **Zero black-box admission trust**: anyone can read all 12 invariants (`ed25519-dalek` + `getrandom` only), compile from source, and verify any `.ibc.json` artifact independently of our compiler. |
| **Formal Specifications** (`.ibc.json` Proof-Carrying Bytecode format, `PolicyCap` rules, machine-readable `.infal` Controlled NL spec) | [`spec/`](spec/README.md) | **MIT Open Source** ([`LICENSE-MIT`](LICENSE-MIT)) | Zero format lock-in: third parties can build independent verifiers, linters, or analysis tools against an open wire format. |
| **Host Embedding SDKs & MCP Integration** (C header, Python `ctypes`, Node.js bridge, Official MCP Registry manifest) | [`sdks/`](sdks/README.md), [`mcp/`](mcp/README.md) | **MIT Open Source** ([`LICENSE-MIT`](LICENSE-MIT)) | Embeds cleanly into existing Python/Node/C/C++/Robotics repos without license friction. |
| **Reproducible Benchmarks, Demos, Kits, Security Challenges & VS Code Extension** | [`benchmarks/`](benchmarks/v057_comparative/README.md), [`examples/`](examples/README.md), [`packages/`](packages/README.md), [`challenges/`](challenges/break-the-gatekeeper/README.md), [`editors/`](editors/vscode-infal/) | **MIT Open Source** ([`LICENSE-MIT`](LICENSE-MIT)) | Full reproducibility and open adversarial verification — zero unverified marketing claims. |
| **Core Compiler, FastVM, Cranelift JIT & Zero-Code Studio Console** | Precompiled 4-platform binaries (`infal`, `infal_embed`) in [GitHub Releases](https://github.com/unfalltable/infal/releases) | **Proprietary / Free Evaluation** ([`LICENSE`](LICENSE)) | Maintained in a separate private repository during preview; funds long-term engineering and enterprise governance features (multi-tenant Studio approvals, hosted Vaults, compliance reporting, SLA). |

---

## 2. Independent Verification Without Touching Any Proprietary Binary

You can verify Infal's admission gatekeeper purely from MIT source code:

```bash
cd verifier
cargo test --locked --release -- --nocapture
cargo run --locked --release --bin infal-verify -- \
  ../challenges/break-the-gatekeeper/target_refund.ibc.json \
  --policy ../challenges/break-the-gatekeeper/target_policy.json \
  --pubkey ../challenges/break-the-gatekeeper/publisher.pub
```

---

## 3. 中文简述：为什么选择「最小内核开源（Open-Core）」

- **不让你盲信黑盒安全**：真正决定一份 AI 编译产物（`.ibc.json`）能否进入生产环境的 **943 行最小守门人（`verifier/`）**、**字节码与语言协议规范（`spec/`）**、**C/Python/Node 宿主 SDK（`sdks/`）**、**全部 4 大支柱基准测试（`benchmarks/`）** 与 **攻防挑战靶场（`challenges/`）** 均采用 **MIT 开源**，15 分钟即可亲手读完并在 1 秒内跑通 10,000 次对抗模糊测试。
- **诚实保留的商业边界**：核心编译器前端、FastVM、Cranelift JIT 以及零代码交付控制台 `infal studio`（含后续团队协作审批、云端签名保险箱与企业合规模板）保留在私有仓库维护；预编译单文件二进制免费开放用于学习、评估、研究与公平评测。
- **诚实披露的信任边界**：`verifier/` 保证的是**字节码准入校验层**公开可审计；VM 与 Cranelift JIT 的运行时内存与执行安全属于独立分层，目前尚未委托外部付费安全机构做第三方审计。
