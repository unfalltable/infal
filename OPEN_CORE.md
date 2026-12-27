# Infal Minimal-Kernel Open-Core Architecture (`OPEN_CORE.md`)

**English** | **中文说明见文末**

Infal follows a **Minimal-Kernel Open-Core** model designed around one simple security principle:

> **The gatekeeper that decides whether AI-authored bytecode is allowed into production — plus its wire specification, SDKs, and benchmarks — MUST be small, compiler-independent, and 100% MIT open-source so anyone can audit it in 15 minutes.**

---

## 1. Three-Repository Ecosystem & Exact Ownership Boundary

| Repository | Visibility & License | Owns (Core Responsibility) | Explicit Non-Goals |
|---|---|---|---|
| **`infal`** ([`unfalltable/infal`](https://github.com/unfalltable/infal)) | **Public** — MIT (`verifier/`, `spec/`, `sdks/`, `packages/`, `examples/`, `benchmarks/`, `challenges/`, `editors/`) + Free Evaluation binaries in Releases | **Single source of truth** for the independent MIT 943-LOC TCB Verifier (`verifier/`), formal specs, public docs, 10 official `.infal` kits, host embedding SDKs (`sdks/python/infal_embed.py`, C, Node), release binaries, and upper-layer reference applications (`examples/`, e.g. Demo 13 Robotics with domain adapters & offline NLP frontend). | Does not host closed-source compiler/VM/Studio Rust source; does not host the standalone Python agent harness. |
| **`infal-harness`** ([`unfalltable/infal-harness`](https://github.com/unfalltable/infal-harness)) | **Public** — **MIT Open Source** (`v0.2.0`) | Zero-dependency Python verifiable runtime & Cloud/Local LLM Agent harness: Ed25519/TCB signed Skill Vault, 4-tier bounded SQLite memory & Top-K recall, `PlanComposer`, self-hosted `.infal` governance kernel + hash-chained audit, and thin strictly-typed `RuntimeSignal` & `DecisionGate` guards (`CONTRACT.md`). | Zero compiler/VM code; zero offline NLP regex heuristics; zero raw nested device-dict parsing; zero hardcoded industry logic. |
| **`pons-core`** (private) | **Private** — Proprietary / Free Evaluation binaries (`infal`, `infal-studio`, `infal_embed`) | Core Rust compiler, FastVM, Cranelift JIT, `infal-serve`, `infal-lsp`, `infal-cli`, `infal-embed`, and the domain-agnostic constitutional governance console **`infal-studio`** (`CONTRACT.md`). | Zero hardcoded industry/business templates; zero upper-layer agent memory/orchestration or device telemetry parsing. |

### Component Breakdown Inside This Repository (`infal`)

| Layer / Component | Path / Artifact | License | Why |
|---|---|---|---|
| **Minimal Auditable TCB Verifier** (`infal-ir`, `943 LOC` `proof.rs`, `infal-verify` CLI, `15/15` red-team + `10,000`-iter fuzzer) | [`verifier/`](verifier/README.md) | **MIT Open Source** ([`LICENSE-MIT`](LICENSE-MIT)) | **Zero black-box admission trust**: anyone can read all 12 invariants (`ed25519-dalek` + `getrandom` only), compile from source, and verify any `.ibc.json` artifact independently of our compiler. |
| **Formal Specifications** (`.ibc.json` Proof-Carrying Bytecode format, `PolicyCap` rules, machine-readable `.infal` Controlled NL spec) | [`spec/`](spec/README.md) | **MIT Open Source** ([`LICENSE-MIT`](LICENSE-MIT)) | Zero format lock-in: third parties can build independent verifiers, linters, or analysis tools against an open wire format. |
| **Host Embedding SDKs & MCP Integration** (C header, Python `ctypes` `infal_embed.py`, Node.js bridge, Official MCP Registry manifest) | [`sdks/`](sdks/README.md), [`mcp/`](mcp/README.md) | **MIT Open Source** ([`LICENSE-MIT`](LICENSE-MIT)) | Embeds cleanly into existing Python/Node/C/C++/Robotics repos without license friction. *(The standalone Python agent runtime harness lives in [`unfalltable/infal-harness`](https://github.com/unfalltable/infal-harness).)* |
| **Reproducible Benchmarks, Demos, Kits, Security Challenges & VS Code Extension** | [`benchmarks/`](benchmarks/v057_comparative/README.md), [`examples/`](examples/README.md), [`packages/`](packages/README.md), [`challenges/`](challenges/break-the-gatekeeper/README.md), [`editors/`](editors/vscode-infal/) | **MIT Open Source** ([`LICENSE-MIT`](LICENSE-MIT)) | Full reproducibility and open adversarial verification — zero unverified marketing claims. |
| **Core Compiler, FastVM, Cranelift JIT & Independent Studio Console** | Precompiled binaries (`infal`, `infal-studio`, `infal_embed`) in [GitHub Releases](https://github.com/unfalltable/infal/releases) | **Proprietary / Free Evaluation** ([`LICENSE`](LICENSE)) | Maintained in private `pons-core`; funds long-term engineering and enterprise governance features. |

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
