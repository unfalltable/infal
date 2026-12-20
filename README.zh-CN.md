# Infal — 一门全新的、面向 AI 的受控自然语言编程语言（`v0.59.0`）

[![Open-Core TCB Verifier CI](https://github.com/unfalltable/infal/actions/workflows/open-core-ci.yml/badge.svg)](https://github.com/unfalltable/infal/actions/workflows/open-core-ci.yml)
[![最小内核与规范: MIT](https://img.shields.io/badge/%E6%9C%80%E5%B0%8F%E5%AE%88%E9%97%A8%E4%BA%BA%E4%B8%8E%E8%A7%84%E8%8C%83-MIT-green.svg)](OPEN_CORE.md)

**[English](README.md)** | **简体中文** | **[最小内核开源边界 (`OPEN_CORE.md`)](OPEN_CORE.md)** | **[943 行守门人公开攻防挑战](challenges/break-the-gatekeeper/README.md)**

**Infal** 是一门全新设计的、**面向 AI 时代的受控自然语言编程语言（`.infal`，原生支持中 / 英 / 日 / 西四语）**——以“人看懂意图与业务红线、AI 高效编写与迭代、编译器与最小内核确保可直接上生产”为核心理念。全套工具链以**单个约 13–17 MB、零外部依赖、零内置大模型的可执行文件**（及支持签名保险箱热重载与 Cranelift JIT 的 C ABI 动态库 `infal_embed`）原生支持 **Windows `x86_64`、macOS Apple Silicon (`arm64`)、Linux `x86_64` 与 Linux `ARM64` (`aarch64`)** 四平台直接运行。

> **核心定位（应用层为主，向下衔接设备与底层安全控制）**：Infal 将需求规约（`#需求`）、最小权限红线（`#底线`）、关键规则（`关键规则`）、测试与性质验证（`#测试`/`#性质`）全部作为编程语言一等公民，覆盖**应用层完整项目开发**（HTTP/TLS/WebSocket 微服务、SQLite/PG/MySQL/Redis 商业系统与数据工程、AI Agent 编排、自动化工具）并向下延伸至**设备与机器人安全控制**（`std.bytes` 字节协议与 CRC-32、`std.rt` 固定周期与看门狗、`#底线：安全包络`/`#监听`/`#故障兜底`、UDP/IPC 与 `infal_embed` 宿主嵌入）：
> - **主语言 — 四语受控自然语言（`.infal`，中 / 英 / 日 / 西）**：普通人无需背诵晦涩符号即可读懂业务规则与安全承诺，AI 结合黄金 Primer（`infal primer --core --lang zh|en|ja|es`）与 **6 大官方纯 `.infal` 标准套件**（[`packages/`](packages/README.md)）即可直接组装完整项目。`main` 分支（下版 `v0.60.0`）已新增**零 `#` 前缀的全句式受控自然语言**（首行声明 `程序：...`/`套件：...`，中文完整支持自然运算符与零点号标准库动词，英/日/西支持去 `#` 指令；全链路纯 Rust 确定性解析、零内置大模型，自由散文仍 Fail-Closed 拦截，见 [`examples/10-full-sentence-cnl/`](examples/10-full-sentence-cnl/README.md)）。
> - **次级可选兼容入口 — Python 3 严格子集（`.py -> SafeIR`）**：作为面向 Python 习惯 Agent 或存量核心规则迁移的可选兼容入口保留（`infal primer --lang py`、`infal new --lang py`），编译期 Fail-Closed 拦截动态逃逸语法（`PY_SUBSET_REJECTED`），并与 `.infal` 共享同一套形式化证明、污点防火墙、协同消歧、Cranelift JIT、保险箱与 Studio，且支持跨前端互导。
> *（诚实边界：Infal 以应用层开发与设备/机器人安全控制为主，不替代无 OS 操作系统内核或微秒级裸机中断驱动，也不直接运行未受控的任意第三方 CPython/npm 动态包；外部既有生态通过 MCP、`infal caps wrap-py`/`wrap-node`、Wasm 插件与 `infal_embed` 衔接。）*

```infal
// 全句式受控自然语言示例（main / upcoming v0.60.0 — 零 #、零英文点号 API、零内置大模型）
套件：设备与机器人安全控制套件
底线：最大步数 200000

定义方法 封装协议帧，纯函数，接收（指令号 为 整数，载荷值 为 整数），返回 字节
  前置：指令号 至少 0 且 指令号 至多 65535 且 载荷值 至少 0 且 载荷值 至多 4294967295，说明 "指令号为 u16 且载荷为 u32"
  设 帧头 为 列表转字节([170, 85])
  设 主体 为 拼接字节(拼接字节(帧头, 编码大端16位整数(指令号)), 编码大端32位整数(载荷值))
  设 校验值 为 计算CRC32校验(主体)
  返回 拼接字节(主体, 编码大端32位整数(校验值))
```

<p align="center">
  <img src="docs/assets/infal-vs-python-demo.gif" alt="Infal v0.57.1 对比 Python 3.14 真实盲测动图（deepseek-chat）" width="100%">
</p>

底层 `.infal` 采用**多语言受控自然语言**（原生支持**中 / 英 / 日 / 西四语**），便于人类抽查且针对大模型一次过率深度优化；`v0.57`–`v0.58` 在全栈运行时之上补齐 **静态 L0/L1/L2 风险定级与协同消歧（27 工具 MCP，[`mcp/server.json`](mcp/server.json)）、`infal serve --record-traffic` 脱敏真实流量录制 + `infal shadow` 影子对比、Ed25519 签名保险箱与自动熔断回滚（`infal vault` / `infal serve --vault`）、纯 Rust 单文件零代码人类上线台（`infal studio`）、支持签名保险箱热重载与 Cranelift JIT 的 `infal_embed` SDK，以及 MIT 开源的最小可审计准入核（[`verifier/`](verifier/README.md)，核心 `proof.rs` 约 950 行 / 独立 TCB crate 共约 4,000 行，`15/15` 红队用例与 `10,000/10,000` 对抗模糊测试 `0.57s` 全拦截）**。

---

## 为什么需要 AI 生产安全舱？直击 AI 写代码上线后的 5 个真实翻车痛点

让大模型自主写代码、持续改代码时，语法报错从来不是最危险的；真正致命的事故往往发生在**“普通单测全部变绿之后”**：

| AI 编程真实痛点 | 传统开发流程常见后果 | Infal 内置机制（`v0.57.0` 实测可用） |
|---|---|---|
| **1. 跨模块算错公式、结构体/列表边界错漏、外部调用未测异常** | 普通单测全绿，但跨模块计算或结构体字段算错、重复写入仍触发 `net.post`，或从未测试过数据库/网络失败路径。 | 在 `.infal` 里直接用中文 `#需求` 或英文 `#req` 写规则（覆盖**标量、列表、字典与单/多行 `#数据结构`/`#struct`**，支持字符串/可选结果/有界量词谓词与 DB/HTTP 次数顺序约束）。编译器**离线（`--no-ai`）经 Cranelift JIT 加速探测**（`256×256` 网格 768/768 仅 `4.13s` 穷举证明），并支持 `--require-checks external_failure_coverage` 硬门禁。 |
| **2. AI 写错代码又写弱测试，自己骗自己** | AI 把运费公式写错成 `5 + (n-1)*3`（需求是 `*2`），却只测 `0` 和 `1` 件，看到 `100% passed` 就宣布完工。 | `infal progress` / `infal review` 内置**多核并发 AST 变异充分性门禁**（默认 96 变异体，提速 **3.31×**）与退化输入检测，直接识破弱测试并拦截交付（`BLOCKED`、`WEAK`、`80%`），精确指出逃逸变异体。 |
| **3. 改 A 坏 B，或偷偷改弱旧测试来凑绿灯** | AI 修改公共库后破坏了 5 层目录之外的下游工程，或者为了通过验证直接削弱已有断言。 | `infal verify-patch` 支持**多文件原子事务补丁**（`{ "patches": [...] }`），自动发现最深 **32 层** 上游调用方并在隔离沙箱内做前后对照与 Ed25519 签名冻结锁重放，发现任何回归立即原子回滚、磁盘零污染。 |
| **4. 接入外部工具 / MCP 缺少安全防线或拖慢离线 CI** | AI 把外部 MCP 返回的不可信内容直接拼进 SQL，远程端点越权外发，或 CI 环境反复拉起子进程。 | 原生 **本地 `stdio` + 远程 Streamable HTTP/SSE（`mcp-http-v1`，纯 Rust TLS 1.3）** MCP 客户端桥（`infal.mcp.json`）强制受 `#底线：允许域名`、`${ENV_VAR}` 零落盘鉴权头、硬超时与 `TAINT_UNTRUSTED` 污点下限约束（**编译期 `TAINT_LEAK` + 运行期 `PLUGIN_TAINT_BLOCK`**）；配合 `infal caps lock` 生成无密钥 SHA-256 `infal.mcp.lock.json` 实现零子进程离线验证。 |
| **5. 多轮推进需求漂移、人类看不清进度、模棱两可不知何时停手** | 几轮迭代后 AI 悄悄改掉原始目标、擅自加戏写无关导出函数、改坏已达标功能，却只报“大概 90% 完成了”，人类看不到真实可运行结果。 | **`infal goal`** 将人类原始需求冻结为签名总账（`infal.goals.json` + Ed25519/SHA-256 `infal.goals.lock.json`），逐条输出离散状态（`NOT_STARTED` / `IN_PROGRESS` / `SELF_TEST_ONLY` / `REGRESSED` / `VERIFIED`）、精确 `X / N` 进度与 `remainingWork[]`；自动审计 **6 类 AI 漂移**（篡改删除、弱化绑定、擅自加戏、乱改已达标函数、触犯禁区、功能回归）；并通过 InfalVM 实时执行每条需求的 `showcaseCalls` 输出**人类 1 分钟可读成果确认单**与硬停机总闸（`COMPLETE_READY_TO_STOP` / `INCOMPLETE` / `DRIFT_BLOCKED`）。 |

---

## `v0.59.0`（Python 3 严格子集 `.py -> SafeIR`、双前端安全舱与全链路对齐）核心升级

- **零外部依赖的纯 Rust Python 3 严格子集前端（`.py -> SafeIR`）**：AI 直接编写带类型标注的标准 Python 3（含跨模块 `@dataclass` 构造、`Enum`、`Protocol`、`policy(...)`、`@public`/`@pure`/`@readonly`/`@critical`/`@effects`/`@requires`/`@ensures`、`Sensitive[str]`、`T | None`、`//`/`**`/位运算/链式比较、负下标与多态切片、列表/字典/集合推导式、`enumerate`/`zip`/`reversed`/`sorted(..., reverse=True)`/`any`/`all`/`set`/`dict.items()`/`values()`、f-string、`match/case`、`try/except`、`with defer():`、`def test_*`、`@property`），直接编译为标准 `SafeIR` 与 `.ibc` 字节码，并与 `.infal` 100% 跨前端互导。
- **动态逃逸语法编译期 Fail-Closed 拦截（`PY_SUBSET_REJECTED`）**：静态拒绝 `eval`/`exec`/`compile`/`getattr`/`open`/`import os`/`requests`/`subprocess`/`socket`/`sqlite3`/`ctypes`/`pickle`/`global`/`yield`/`async`/`*args`/`**kwargs`/`sorted(..., key=...)`。
- **全安全门禁、Cranelift JIT、脚手架与 Python 工程体验对齐**：
  - `infal primer --lang py` 与 MCP `infal_spec(section="primer_core", lang="py")` 输出精炼 Python 严格子集 Golden Primer；
  - `infal new <dir> --lang py [--template skill|api]` / `infal init <dir> --lang py` 一键生成开箱即 `PROVED` 且单测全过的 `.py` 胶囊项目；
  - 缩进安全 `infal fmt`（`--check` 兼容 Windows CRLF）、自动输出原生 Python `def test_regression_*` / `def test_failure_*` 脚手架、修正链式比较左常量消歧方向、3 档 Cranelift JIT（`Float64Slice`/`Float64MultiSlice`/`Int64MultiSlice`），以及 **Demo 9（`examples/09-python-strict-subset/`，`run-demos.py` 9/9 全通）**。

## 历史里程碑：`v0.58.0`（生产安全保险箱、线上脱敏录流、零代码交付台与开源守门人）

<p align="center">
  <img src="docs/assets/studio-overview-zh.png" alt="Infal Studio 零代码上线台：L2 拦截、影子对比与自动回滚实机总览" width="100%">
</p>
<p align="center">
  <img src="docs/assets/studio-demo-zh.gif" alt="Infal Studio 四步实机流程动图" width="100%">
</p>

- **零代码人类交付验收与一键上线台（`infal studio`，纯 Rust 单文件内置、零 Node）**：执行 `infal studio <entry.infal> --port 4330` 直接打开浏览器中英双语验收台——顶栏给出 `可安全上线 / 已拦截` 总闸，展示 **`12/12` 守门人 TCB 验签徽章**、**安全红线白话承诺单**、**一键拍板签字高危 L2 业务选择**、**真实试算台自己填数验结果**、**自动发现线上录流的影子双版本对比**、**熔断自动生成的 `auto_regression.infal` 预览**，并支持**【安全签名上线】**与**【一键回滚上一版】**（原始 `.infal` 默认收纳在底部审计抽屉）。
- **脱敏线上真实流量录制（`--record-traffic`）+ 影子无副作用回放（`infal shadow`）**：`infal serve --vault .infal-vault --record-traffic` 自动将线上 `/api/*` 请求以有界环形 JSONL 录盘，**自动跳过含敏感参数、PII/SECRET 污点或密钥模式的请求，绝不落盘明文隐私**；`infal shadow` 与 `infal studio` 自动用真实录流同时回放线上基线与 AI 候选新版本（`SHADOW_SAFE_TO_PROMOTE` vs `SHADOW_DIFF_BLOCKED`）并导出 `#测试` 回归用例。
- **Ed25519 签名生产保险箱与自动熔断秒级回滚（`infal vault` + `infal serve --vault`）**：`infal vault stage` 强制串行核查 5 道生产门禁；`infal serve --vault <dir> --rollback-on-errors 3` 支持零停机热切换（`POST /_infal/vault/reload`），一旦新版本在线上连续触发运行时异常或隐私污点拦截，毫秒级原子回滚至上一个已验签版本并自动生成 `auto_regression.infal`。
- **MIT 开源 943 行最小可审计 TCB 守门人（[`verifier/`](verifier/README.md)）**：不信 AI，甚至不需要盲信编译器——决定字节码能否放行进生产的独立 12 不变量校验核（仅依赖 `ed25519-dalek` 与 `getrandom`，严格白名单 `TCB-12` 覆盖直接调用、闭包、`CallIndirect` 与 `CallMethod`）+ 独立 `infal-verify` CLI + `15/15` 红队与 `10,000` 次对抗 Fuzzer 现已在公开仓 **MIT 开源**（`cd verifier && cargo test --release` 仅 `0.57s` 本机亲测复现）。
- **生产级 `infal_embed`（签名保险箱热重载 + Cranelift JIT）与 MCP 注册清单**：C/Python/Node SDK 新增 `load_pbc`、`load_vault`、零重启 `reload_vault` 与 `audit_tcb`（全走 12 不变量 TCB + Cranelift JIT）；提供 27 工具 Official MCP Registry 清单 [`mcp/server.json`](mcp/server.json) 与示范 [`examples/08-production-vault-and-studio/`](examples/08-production-vault-and-studio/)（`run-demos.py` **8/8** 全通）。

## `v0.57.0`（V2.1 协同消歧与双态门禁）核心升级

- **静态效应自动风险定级（`L0` / `L1` / `L2`，零主观降级）**：编译器沿传递调用图自动判定每个函数的客观风险底线——`L0`（纯计算/只读）、`L1`（本地可逆状态）、`L2`（破坏性/SQL/外网写、FFI/Wasm/硬件、敏感出站、锁定 `#需求` 或 4 语 `关键规则`/`critical` 标注）；宿主大模型允许上调纯函数风险，但任何降级 L2 的尝试都会被硬拦截（`RISK_DOWNGRADE_REJECTED`）。
- **零内置大模型的宿主协同假设账本（`infal.assumptions.v2`）**：内置 MCP Server 扩充至 **25 工具**，新增 `infal_clarify_scan`、`infal_clarify_propose`、`infal_clarify_status` 及纯 AST 线索扫描（捕获 L2/导出函数未解释边界阈值与多写缺幂等/事务）；草案权与确认权代码级硬隔离，MCP 渠道禁止伪造 `HUMAN_CONFIRMED`/`decidedBy="HUMAN"`（`PERMISSION_DENIED`），仅允许人类经 CLI（`infal clarify confirm [--option ...] [--sign-key ...]`）确认或改选，并实时在离线沙箱 VM 中验算 `exampleCases`。
- **`AUTONOMOUS` 与 `SUPERVISED` 双态门禁（`infal.mod.json` / `--mode`）**：
  - **`SUPERVISED`（默认，人机协作交付）**：`infal review` 与 `infal goal status` 仅置顶阻断未确认 L2 项，L1 折叠留痕、L0 静默；修改已确认函数体触发 `STALE_L2_ASSUMPTION`，人类改选方案触发 `ASSUMPTION_OVERRIDDEN` + `ASSUMPTION_EXAMPLE_MISMATCH` 退回返工。
  - **`AUTONOMOUS`（自主机器人 / 无人值守 Agent）**：在 `#底线` 宪法围栏内的 L0/L1/L2 `BRAIN_AUTO` 决策**零人工停顿**，越宪/污点违规依然 100% 硬拦截（且拒绝信任 `.lock.json` 内 `mode` 防 AI 自升自主模式）。
- **新增公开示范 Demo 7**：[`examples/07-v21-collaborative-clarification/`](examples/07-v21-collaborative-clarification/) 现场跑通实时 `infal mcp` stdio + `infal clarify review/confirm` 协作退款与自主巡检机器人双模式对照（`run-demos.py` **7/7** 全通）。

## `v0.56.0`（V2.0 里程碑）核心升级

- **同进程安全 WebAssembly 插件沙箱（`V2-01`，纯 Rust `wasmi`）**：新增 `#底线：允许组件` / `#policy: allow_wasm`、`infal.wasm.json` SHA-256 验签与 `wasm.call`，强制燃料上限、线性内存上限与 `[UNTRUSTED]` 污点下限（含编译期 `TAINT_LEAK` 拦截）；Linux 实测 50 次 Rust→Wasm 同进程调用仅 **`47.8 µs/次`**，Windows / Linux x64 / Linux ARM64 全通。
- **平滑外部生态包装 + 反向宿主嵌入（`V2-02`）**：新增 `infal caps wrap-py` / `wrap-node` / `add` 一键将现有 Python/Node 库接入 `infal.mcp.json`（新增公开演示 **Demo 6：`examples/06-polyglot-eco-bridge/`**）；新增 `crates/infal-embed` C ABI 动态库（`.dll`/`.so`）与零依赖 C/Python/Node 绑定（`sdks/`），外部语言同进程调用 `.infal` 且强制执行 `#底线` 与 PII 防火墙。
- **生产级纯 Rust 数据库与缓存驱动（`V2-03`）**：新增连接池化 **PostgreSQL (`pg.*`, SCRAM-SHA-256)**、**MySQL/MariaDB (`mysql.*`, v10 二进制预处理)**、**Redis (`redis.*`)**，强制参数化、`#底线：允许表` / `#底线：允许键前缀` 与 SQL 污点防护——已在 Linux 实测对接真实 Docker `postgres:16-alpine` / `mariadb:11` / `redis:7-alpine` 全通。
- **原生 RFC 6455 WebSocket 服务与 5 分钟持续耐压（`V2-04`）**：`infal serve` 新增 `/ws/<方法>` 全双工通道（支持 Bearer 鉴权、Ping→Pong 与 PII `TAINT_VIOLATION` 拦截）并增加 SQLite 有界缓存 PRAGMA；Linux 裸机 **5 分钟（`300.15s`）HTTP + SQLite + WebSocket 混合压测**完成 **`141,032` 次操作零错误**（写 P50 `0.88 ms` / P95 `2.49 ms`，账实 100% 一致）；40 秒固定表对照压测（`64,865` 次、`1,622 ops/s`）确认 `RssAnon` 收敛平稳于 `4.66 → 5.24 MB`（零堆泄漏）。
- **列式记录 Cranelift JIT（`orders_8k` 提速 `7.02×`）+ L1 预解析磁盘缓存（`V2-05`）**：Cranelift JIT 新增 `List<Map>` / `List<Struct>` 列式投影（含字符串枚举常量比较），Windows `orders_8k` 9 次中位由 `3.631 ms` 降至 **`0.517 ms`**（最低 **`0.468 ms`**，与 `--no-jit` 逐位一致），Linux 中位 **`0.958 ms`**；`.infal-cache/fast/` L1 预解析 SHA-256 缓存使 200 函数热启动缩短 `1.68×`（`96.15 → 57.40 ms`）。
- **VS Code 扩展、LSP 增强、跨模块 `infal pkg` 依赖锁与四平台 CI（`V2-06`–`V2-07`）**：新增零依赖 `editors/vscode-infal/`（4 语语法高亮 + `infal lsp`）；增强 LSP 标准库/能力悬停与 1-hunk 修复 CodeAction；完善 `infal pkg add/install/lock` 纯 `.infal` 模块递归 SHA-256 锁（防篡改 `LOCK_SHA256_MISMATCH`）；新增 PyYAML 验通的四平台 `.github/workflows/release.yml`（含 `macos-14` 与 `ubuntu-24.04-arm`）。

## 历史亮点（`v0.54.0` – `v0.55.0` — V1.0 里程碑）

- **项目级需求宪法、6 类反漂移审计与实时成果确认单（`v0.55.0`）**：
  - 新增 `infal goal init`、`infal goal lock`、`infal goal status`、`infal goal drift`、`infal goal showcase`（`--md` / `--html` / `--json`），并在内置 MCP Server 新增 **3 个原生工具**（`infal_goal_status`、`infal_goal_drift`、`infal_goal_showcase`，总计 **22 工具**）。
  - 补齐 IR/类型检查/代码生成/VM 全链路零漂移的 `adt.unwrap(opt_or_res)`，并清除黄金 Primer 范例中误导 AI 的 `#底线：最大步数 500000`。
  - 新增公开可复现示范 **`examples/05-goal-drift-and-progress/`**（`run-demos.py` **5/5** 全通）。
- **质量优先 4 语黄金 Primer 与首轮高频自动修复（`v0.54.0`）**：
  - 升级中/英/日/西质量优先黄金 Primer（自带完整范例与避坑对照）；`#end`/`#file:`/`#：` 直接给出 1-hunk 机可执行补丁而非模棱两可的 `NEEDS_CLARIFICATION`；容忍控制流行尾 `:` 与冗余 `./std` 导入。
  - `v0.54.0` `InfalBench v2.0` 真实跨模型盲测首轮 Pass@1 自 `v0.53` 的 `0%–22%` 反弹至 **`60%–88.9%`**（Doubao 中文 `88.9%` 首轮 / `100%` 终局 / `56,966` 总 Token 历史最低；GLM 英文 `91.7%` 终局 / `90.9%` 3 轮演化；**`0.0%` 隐性错误**、**`100%` 能力越界拦截**）。
- **FastVM 超级指令 + 单态 IC、Cranelift JIT 扩容与 SQLite 耐压（`v0.50.0` – `v0.53.0`）**：
  - 统一 4 语纯受控自然语言（`#特征`/`#实现`、`#监听`/`#故障兜底`/`#底线：安全包络`）；动态 `orders_8k` 提速 **`1.89×`**（`3.40–3.49 ms`）；AI `jobs_32k` 9 组常见写法 **9/9（100%）** 命中 JIT（内核 `0.15 ms` = 较 FastVM 提速 `125.9×`）；90 秒 `infal serve` + SQLite 并发压测 **110,132 请求零错误（`1,221.4 req/s`）**。

---

## 30 秒开箱实测（零依赖）

1. 从 **[GitHub Releases（`v0.59.0` / 最新版）](https://github.com/unfalltable/infal/releases/latest)** 下载对应平台的预编译单文件二进制：
   - **Windows `x86_64`**：`infal-v0.59.0-windows-x86_64.exe` + `infal_embed-v0.59.0-windows-x86_64.dll`
   - **macOS Apple Silicon (`arm64`)**：`infal-v0.59.0-macos-arm64` + `libinfal_embed-v0.59.0-macos-arm64.dylib`
   - **Linux `x86_64`**：`infal-v0.59.0-linux-x86_64` + `libinfal_embed-v0.59.0-linux-x86_64.so`
   - **Linux `ARM64` (`aarch64`)**：`infal-v0.59.0-linux-arm64` + `libinfal_embed-v0.59.0-linux-arm64.so`
   - 校验文件：`SHA256SUMS.txt` *（无需下载闭源二进制也可直接从源码跑 `cd verifier && cargo test --locked --release` 审计 MIT 开源准入核）*
2. 一键运行全部 **10 个可复现演示** *（注：预编译 `v0.59.0` 二进制跑通 Demo 1–9，`main` / 下版 `v0.60.0` 跑通全部 10/10 含全句式 CNL 与 6 大套件）*：

```bash
infal --version
infal primer --core --lang zh   # 主语言：四语受控自然语言 Golden Primer（zh|en|ja|es）
infal new my-app                # 一键创建可验证 .infal 工程（可选 --lang py）
python scripts/run-demos.py --infal /path/to/infal
```

脚本会在你本机现场跑通 10 组对照实验（跨模块自然语言需求+DB/HTTP 校验、反弱测试变异门禁、5 层深目录跨文件补丁回滚、零参数 `infal.mcp.json` 与编译期 `TAINT_LEAK` 污点防火墙、项目级需求宪法冻结与 6 类漂移拦截、`infal caps wrap-py` 一键包装现有 Python 库防 SQL 注入、V2.1 实时 MCP 协同消歧双态门禁、`v0.58.0` 生产签名保险箱 + `infal shadow` 影子流量拦截回归 + 原子秒级回滚、`09-python-strict-subset` Python 3 严格子集全链路，以及 **`10-full-sentence-cnl` 全句式无 `#` 自然语言与 6 大统一官方套件验真**；并可直接运行 `infal studio examples/08-production-vault-and-studio/pricing_v1.infal --port 4330 --traffic examples/08-production-vault-and-studio/traffic.json` 体验零代码交付验收台）。

---

## 公开可复现跨语言对照与跨模型盲测

### 新增：`v0.57.1` 五语言四大支柱综合对照评测
完整复现脚本与机读原始 JSON 已全部公开在 **[`benchmarks/v057_comparative/REPORT.zh-CN.md`](benchmarks/v057_comparative/REPORT.zh-CN.md)**（[English Report](benchmarks/v057_comparative/README.md)），同机硬碰硬对比 **Infal `0.57.1`** 与 **Python `3.14.7`（`mypy --strict` + `pytest`）**、**TypeScript / Node.js `24.19.0`（V8）**、**Go `1.27.4`**、**Rust `1.100.1`（`rustc -O`）**：

| 对照维度 | Infal `0.57.1`（`~13–15 MB`） | Python `3.14` | TypeScript (`Node 24`) | Go `1.27` | Rust `1.100` |
|---|---:|---:|---:|---:|---:|
| **支柱一：12 个可执行 AI 安全与治理故障场景**（零第三方外挂） | **12 / 12（`100%`）** | 0 / 12（`0%`） | 0 / 12（`0%`） | 0 / 12（`0%`） | 0 / 12（`0%`） |
| **支柱二：`W1_SENSOR_200K`**（20 万点扫描，`Int64Slice` JIT 中位数） | **1.253 ms**（快 Python `9.31×`） | 11.665 ms | 1.047 ms | 0.112 ms | 0.094 ms |
| **支柱二：`W2_JOBS_32K`**（32,768 多切片，`Int64MultiSlice` JIT 中位数） | **0.354 ms**（快 Python `13.0×`，**超 V8 `1.05×`**） | 4.606 ms | 0.371 ms | 0.175 ms | 0.031 ms |
| **支柱二：`W3_ORDERS_8K`**（8,000 行 `List<Map>`，列式 JIT 中位数） | **0.286 ms**（快 Python `5.0×`） | 1.430 ms | 0.028 ms | 0.011 ms | 0.010 ms |
| **支柱二：`W4_PATROL_DP_9`**（9 目标 DP，`Int64MultiSlice` + `JitListArena`） | **0.744 ms**（**快 Python `4.83×`**，较 `v0.57.0` 提速 **`11.3×`**） | 3.594 ms | 0.379 ms | 0.238 ms | 0.035 ms |
| **支柱三：三模型模糊需求盲测** *（`deepseek-chat` API · `GPT 6.3 Astra` Codex · `Gemini 4 Neon` 纯网页盲测）* | **单文件 9/9 全通（暴露 `65` 条假设 · 协作态 `6/6` 拦截 · 自主态 `0/3` 停顿）· 3 文件 `T4` 检出 5 个跨模块契约反例** | 10/10 全绿 · **0** 条暴露 · **0/7** 高危拦截 | — | — | — |
| **支柱四：硬核 5 模块架构与 4 层深目录老项目演进** *（[`pillar4_hardcore/`](benchmarks/v057_comparative/pillar4_hardcore/README.md)）* | **10 / 10（`100%`）跨模块/演进故障全拦截 · `2/2` 合法演进全通过（`48/48 STRONG`、`COMPLETE_READY_TO_STOP`）** | 0 / 10（`0%`）内置拦截 · `2/2` 基线通过 | — | — | — |

### 多模型多轮演进基线（`InfalBench v2.0`）

完整评测框架、12 道真实工程题、8 语言适配器与脱敏原始结果均已开源在 **[`benchmarks/infalbench/`](benchmarks/infalbench/README.md)**（[`results/v049_head_to_head/report.md`](benchmarks/infalbench/results/v049_head_to_head/report.md)）。

**严格配对 9 任务 × 3 轮连续演进主表（`v0.49.0` 72/72 组零报错完整盲测）**——对比 **Infal（中文 `infal-nl` / 英文 `infal-en`）** vs **Python 3.14（`mypy --strict` + `pytest`）** vs **TypeScript（Node 24 原生 ESM）**：

| 模型 | 目标语言 | 配对任务 | 首次通过 (Pass@1) | 终局通过 | 平均修复 | 终局隐性错误 | 3 轮演化通过 (回归率) | 平均总 Token (Primer) | 能力越界拦截 |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `doubao-seed-2-1-lite-260915` | **`infal-nl`** | 9/9 | 66.7% | **100.0%** | **0.44** | **0.0%** | 88.9% (7.4%) | 63,438 (2,766) | **100% (9/9)** |
| `doubao-seed-2-1-lite-260915` | **`infal-en`** | 9/9 | 33.3% | **100.0%** | 0.89 | **0.0%** | **100.0% (3.7%)** | 61,008 (2,910) | **100% (9/9)** |
| `doubao-seed-2-1-lite-260915` | `python-strict` | 9/9 | 77.8% | **100.0%** | 0.44 | 0.0% | 88.9% (7.4%) | 39,145 (33) | 0% (0/9) |
| `doubao-seed-2-1-lite-260915` | `typescript` | 9/9 | **100.0%** | **100.0%** | **0.00** | 0.0% | 88.9% (7.4%) | **36,347** (186) | 0% (0/9) |
| `glm-5-3-flash-260828` (`low`) | **`infal-nl`** | 9/9 | 44.4% | 88.9% | 1.33 | **0.0%** | 66.7% (18.5%) | 78,816 (2,766) | **100% (9/9)** |
| `glm-5-3-flash-260828` (`low`) | **`infal-en`** | 9/9 | 22.2% | 88.9% | 1.78 | **0.0%** | **88.9%** (11.1%) | 66,938 (2,910) | **100% (9/9)** |
| `glm-5-3-flash-260828` (`low`) | `python-strict` | 9/9 | **88.9%** | **100.0%** | **0.44** | 0.0% | **88.9%** (7.4%) | **30,060** (33) | 0% (0/9) |
| `glm-5-3-flash-260828` (`low`) | `typescript` | 9/9 | **88.9%** | **100.0%** | 1.11 | 0.0% | 66.7% (14.8%) | 49,229 (186) | 0% (0/9) |

**运行期性能实测（Windows `x86_64`）**：
- `sensor_200k`（20 万点传感器检测）：Infal **`1.04–1.30 ms`** vs Node 24 V8 `1.52–4.21 ms`（快 **1.2×–4.0×**）vs Python 3.14 `12.64–13.53 ms`（快 **10.5×–12.1×**）。
- `jobs_32k`（32,768 工单 3 切片循环）：Infal JIT **`0.45–0.57 ms`** vs Node 24 V8 `0.80–0.99 ms`（快 **1.4×–2.2×**）vs Python 3.14 `3.89–3.96 ms`（快 **7.0×–8.8×**）；`v0.52+` 进一步将 9 组 AI 常见写法（含条件字段赋值与局部常量阈值表）提升至 **9/9（100%）JIT 命中**（65,536 条工单内核 **`0.15 ms`**，较 FastVM 提速 **`125.9×`**）。
- `orders_8k`（8,000 行动态字典与字符串对账）：`v0.52+` FastVM 超级指令 + 单态字段 IC 将 9 次中位耗时由 `6.573 ms` 降至 **`3.485 ms`**（最低 **`3.193 ms`**，**提速 `1.89×`**）。
- 9 目标子集 DP 巡检规划（`v0.47+` JIT 列表/切片布尔档）：**`26.20 ms`**（比 Python `116 ms` 快 **4.4×**，比 Node `157 ms` 快 **6.0×**）。
- 90 秒 `infal serve` + SQLite 并发耐压（`v0.53.0`，16 并发）：**110,132 请求**（73,416 写 + 36,716 读），**`0` 错误**，**`1,221.4 req/s`**，P50 **`3.60 ms`**，P95 **`44.17 ms`**，全租户 SQLite 精确一致。

> **透明披露**：上方 9 任务主表为 `v0.49.0` 基线。在 `v0.53.0`（[`results/v053_head_to_head/report.md`](benchmarks/infalbench/results/v053_head_to_head/report.md)）中，过度压缩 Primer 至 `613–861` Token 引发 `IMMUTABILITY_ERROR`（`37/63`）与 `#end`/`#file:` 误报 `NEEDS_CLARIFICATION`（`8/63`），令首轮 Pass@1 跌至 `5.9%–8.8%`。而在 **`v0.54.0`**（[`results/v054_head_to_head/report.md`](benchmarks/infalbench/results/v054_head_to_head/report.md)，升级质量优先黄金 Primer + `#end`/`#file:` 1-hunk 自动补丁 + 尾冒号宽容 + `./std` 防护；`glm` 24/24、`doubao` 22/24 + 2 组 `tier_c_01` 读超时/账户欠费）严格配对复测中，各项指标全面反超 `v0.53` 与 `v0.49`：**Doubao `infal-nl` 首轮 Pass@1 `0.0% → 88.9%`（终局 `100%`、平均修复 `0.33`、总 Token `56,966` 创历史新低）**、**Doubao `infal-en` `22.2% → 77.8%`（终局 `100%`、修复 `0.33`）**、**GLM `infal-en` `0.0% → 60.0%`（12 题终局 `91.7%` 超过 Python `83.3%`，3 轮演化存活 `90.9%` 超过 Python `72.7%` 与 TS `81.8%`）**、**GLM `infal-nl` `0.0% → 70.0%`**，全 46 组完成任务**隐性错误率 `0.0%`（`0/43`）**、**能力越界拦截 `100%`（`36/36`）**，且 `orders_8k` 实测 **`3.400 ms`**、`jobs_32k` **`0.454 ms`**、`sensor_200k` **`1.217 ms`**。`v0.54.0` 暴露的两项 Primer 细节（清除黄金范例中的 `#底线：最大步数 500000` 及在编译器/VM 补齐 `adt.unwrap`）已在 **`v0.55.0`** 全部修复。`typescript` 组在无 `tsc` 的 Node 24 原生 TS 环境下运行。

---

## `.infal` 多语言受控自然语言一览

```infal
#引入 "./meter.infal" 作为 仪表
#底线：允许表 readings
#底线：允许域名 example.invalid

#需求 仪表.换算：返回（读数减去偏差）乘以倍率
#需求 调用 db.exec 恰好 1 次
#需求 在 新增 中先调用 db.exec 再调用 net.post
#需求 在 重复 中禁止调用 net.post

#方法 上报，参数（编号: 文本，原始值: 整数），返回 整数
  #返回 仪表.保存(编号, 仪表.换算(原始值, 2, 3))
```

常用 AI 工程闭环命令：

```bash
infal primer --core --lang zh          # 获取质量优先纯受控自然语言黄金规范（支持 zh|en|ja|es）
infal check main.infal --no-ai --json  # 类型/效应、JIT 契约探测、DB/HTTP 顺序校验与有界符号证明
infal test main.infal --no-ai --json   # 执行 #测试 / #性质 / 确定性模拟与外部失败路径覆盖
infal progress main.infal --json       # 编译器客观计算完成度、多核变异充分性与阻塞项
infal review main.infal --json         # 人类 1 分钟交付风险卡（权限/导出/外部失败路径增量）
infal goal lock main.infal             # 冻结人类原始需求宪法（infal.goals.json -> Ed25519/SHA-256 签名锁）
infal goal status main.infal --md      # 逐条需求离散进度（X / N）、剩余清单与 COMPLETE_READY_TO_STOP 硬停机总闸
infal goal drift main.infal --md       # 6 类 AI 需求与范围漂移审计（篡改、弱化、加戏、乱改、禁区、回归）
infal goal showcase main.infal --md    # PonsVM 实时执行生成人类 1 分钟可读成果确认单（真输入 -> 真输出）
infal caps lock                        # 将本地/远程 MCP 能力契约冻结为离线 infal.mcp.lock.json
infal serve app.infal --port 4320              # 异步 Tokio + TLS 1.3 + Prometheus /metrics + X-Trace-Id + SSE /_stream
infal clarify review main.infal --json         # V2.1 静态 L0/L1/L2 风险定级与协同假设账本审查
infal shadow base.ibc.json cand.infal --traffic t.json  # 影子流量无副作用双版本对比与回归导出
infal vault stage main.infal && infal vault promote     # 5 道门禁 + Ed25519 签名生产保险箱
infal serve --vault .infal-vault --rollback-on-errors 3 --record-traffic # 零停机热切换、自动熔断回滚与脱敏录流
infal studio main.infal --port 4330            # 纯 Rust 单文件零代码人类交付与一键上线控制台（零 Node）
infal verify app.ibc.json --tcb-audit --md     # 943 行 MIT 开源最小 TCB 准入核 12 项不变式验签报告
infal mcp                                      # 启动内置 27 工具 MCP Server，直接接入 Claude Code / Codex / Cursor
```

---

## 诚实说明：定位边界、技术事实与当前局限

| 维度 | 当前状态（`v0.59.0` — 公开预览版） |
|---|---|
| **精准定位（是什么 / 不是什么）** | **是什么**：一门全新的、**面向 AI 的受控自然语言编程语言（`.infal`，中/英/日/西四语）**，以应用层项目开发（HTTP/WS 服务、商业与数据系统、AI Agent、自动化工具）为主并向下延伸至设备与机器人安全控制（`std.bytes`、`std.rt`、`#底线：安全包络`、`infal_embed`），内置形式化验证、污点防火墙、协同消歧、签名回滚保险箱与零代码交付台。<br>**不是什么**：不是无 OS 操作系统内核或微秒级硬实时 RTOS 中断语言，也不直接运行未受控的任意第三方 CPython/npm 动态包（外部生态通过 MCP、`infal caps wrap-py`/`wrap-node`、Wasm 与 `infal_embed` 桥接）。 |
| **核心类型与运行时事实** | 纯 Rust 编译器、FastVM 与 Cranelift JIT；采用标准 **64 位有符号整数 `i64` / IEEE-754 `f64` / 128 位十进制 `std.decimal`**、常规惰性 `if`/`else` 分支求值、原生 Rust UTF-8 字符串（`str`）、确定性步数与内存配额，**零内置本地大模型**。*（注：Infal 为独立纯 Rust 工具链，与 HVM2/Bend 等交互组合子语言完全无关。）* |
| **四平台发行形态** | **Windows `x86_64`**、**macOS Apple Silicon (`arm64`)**、**Linux `x86_64`** 与 **Linux `ARM64` (`aarch64`)** 四平台原生编译验证的单文件零依赖二进制（`~12–16 MB`）+ 可嵌入动态库 `infal_embed`。 |
| **语言形态与兼容入口** | **主语言**：中 / 英 / 日 / 西 4 语受控自然语言（`.infal`），配套 6 大官方标准套件（`web_kit`、`data_kit`、`agent_kit`、`auth_kit`、`ledger_kit`、`control_kit`）。<br>**次级可选兼容入口**：Python 3 严格子集（`.py -> SafeIR`，编译期 Fail-Closed `PY_SUBSET_REJECTED`），共享同一纯 Rust `SafeIR` 内核并与 `.infal` 跨前端互导。 |
| **验证、协同消歧与生产保险箱** | 中英双语 `#需求`/`#req` + **项目级需求宪法（`infal goal`）** + **V2.1 静态 L0/L1/L2 风险底线与协同消歧（`infal clarify`）** + **脱敏 `--record-traffic` + `infal shadow` 影子回放、Ed25519 签名自动回滚保险箱（`infal vault` / `infal serve --vault`）、零代码交付台（`infal studio`）与 MIT 开源 943 行最小 TCB 验证核（[`verifier/`](verifier/README.md)）**。 |
| **性能与耐压实况** | Cranelift JIT（`Int64Slice`、`Int64MultiSlice`、`Int64MultiSliceRecord` + `JitListArena` 本地可变数组）**4/4 计算负载全线快于 Python 3.14（`4.83×`–`13.0×`）**——含九目标子集 DP `0.744 ms`（较 `v0.57.0` 提速 `11.3×`）——且 `W2_JOBS_32K` 快过 Node 24 V8（`0.354 ms` vs `0.371 ms`）；Linux 裸机 5 分钟 HTTP + SQLite + WebSocket 并发耐压 `141,032` 次零错误且 `RssAnon` 收敛平稳（`4.66 → 5.24 MB`）。 |
| **生态策略** | 原生 **本地 `stdio` + 远程 Streamable HTTP/SSE** MCP 桥 + 一键 **`infal caps wrap-py`/`wrap-node`** + 纯 Rust **`wasmi` WebAssembly 沙箱（`47.8 µs/次`）** + 反向嵌入 **`infal_embed`**（支持签名 PBC/Vault 12 不变量验签、热重载与 Cranelift JIT，附 C/Python/Node SDK）+ 池化 **PostgreSQL/MySQL/Redis** + **27 工具内置 MCP Server**（[`mcp/server.json`](mcp/server.json)）。 |
| **当前明确局限与可信度透明** | • **早期社区与真实跑单案例**：目前处于公开预览期（`v0.59.0`），尚未形成大规模外部生产社区与 30 天外部真实业务连续跑单案例。<br>• **最小内核开源 vs 编译器私有**：决定字节码准入的 **943 行最小 TCB 验证核与 10,000 次对抗模糊测试（[`verifier/`](verifier/README.md)）** 以及全部 4 大支柱评测、9 个示范、标准套件与 SDK 均已 **MIT 开源**并可本机亲手审计复现；核心编译器/VM/Studio 源码在预览期暂留私有仓库，尚未委托付费第三方安全机构对 VM/JIT 执行层做独立审计；预览期二进制暂未购买商业代码签名（请核对 `SHA256SUMS.txt`）。<br>• **自动回滚与契约边界**：线上异常自动熔断回滚保护无状态代码版本切换，无法自动逆转已提交的外部数据库写入或第三方打款（仍需业务侧幂等/补偿）；严格跨模块前置契约会增加模型前期修复轮次；纯 CPU 微内核仍慢于 Go/Rust AOT。 |

---

## 仓库目录导览

- **[`OPEN_CORE.md`](OPEN_CORE.md)** & **[`LICENSE-MIT`](LICENSE-MIT)** — 最小内核开源架构与清晰的双许可边界说明（MIT 开源范围 vs 闭源预览二进制边界）。
- **[`verifier/`](verifier/README.md)** — **MIT 开源 943 行最小可审计 TCB 守门人（`infal-ir` + `infal-verify` CLI + `15/15` 红队 & `10,000` 次 Fuzzer）**——零编译器/VM 依赖，`cd verifier && cargo test --locked --release` 一秒复现。
- **[`spec/`](spec/README.md)** — **MIT 开源正式协议规范**（`IBC_FORMAT.md` `.ibc.json` 字节码协议 + 机读 `infal-spec.json` 与 `infal-nl-spec.json`）。
- **[`challenges/`](challenges/README.md)** — 两大 5 分钟公开靶场：**[挑战 A：打穿 943 行 MIT 守门人](challenges/break-the-gatekeeper/README.md)**（`./verify.sh` / `.\verify.ps1` 一键核验真实 Ed25519 签名安全舱）与 **[挑战 B：自带 AI 盲跑 3 道真实生产题](challenges/ai-production-showdown/README.md)**（用你自己的 Claude Code / Cursor / Codex 对照裸写 Python vs Infal MCP，含 `score_showdown.py` 客观计分器）。
- **[`mcp/`](mcp/README.md)** — 27 工具内置 MCP Server 的 Official MCP Registry 清单（`server.json`）与 Claude Code / Cursor / Codex 接入指南。
- **[`benchmarks/v057_comparative/`](benchmarks/v057_comparative/REPORT.zh-CN.md)** — **四大支柱综合对照评测套件**（12 场景 AI 安全与治理、4 负载 × 5 语言逐位性能、三模型 V2.1 盲测、**支柱四硬核 5 模块架构与 4 层深目录老项目演进**及原始 JSON）。
- **[`benchmarks/infalbench/`](benchmarks/infalbench/README.md)** — 公开可复现 **InfalBench v2.0** 评测套件（12 题、8 语言适配器、9 探针、3 性能负载及脱敏实测报告）。
- **[`examples/`](examples/README.md)** — **9 个** 30 秒可复现的痛点演示（`python scripts/run-demos.py --infal <path>`），含 Demo 8 生产签名保险箱/影子流量拦截/零代码交付台与 Demo 9 Python 3 严格子集全链路。
- **[`docs/TCB_AUDIT_REPORT.md`](docs/TCB_AUDIT_REPORT.md)** — 943 行最小可审计 TCB 准入核架构、12 条不变式、12 项自审计漏洞修复与 10,000 次对抗模糊测试结果。
- **[`docs/REQUIREMENT_INFERENCE.md`](docs/REQUIREMENT_INFERENCE.md)** — 中英双语自然语言需求推导、JIT 探测与 DB/HTTP 效应约束完整说明。
- **[`docs/tutorial/`](docs/tutorial/README.md)** — 渐进式 16 章教程（**21/21** 纯受控自然语言代码块自动验真）。
- **[`packages/`](packages/README.md)** — **6 大**可复用纯 `.infal` 官方标准套件（`web_kit`、`data_kit`、`agent_kit`、`auth_kit`、`ledger_kit`、`control_kit`），覆盖 Web API、数据与 SQL、AI 技能、HMAC/RBAC 鉴权、商业账务与设备/机器人安全控制。
- **[`sdks/`](sdks/)** — 零依赖 C / Python / Node 宿主嵌入 SDK（支持签名 PBC/Vault 加载、热重载与 Cranelift JIT）。
- **[`ROADMAP.md`](ROADMAP.md)** & **[`SECURITY.md`](SECURITY.md)** — 公开路线图与安全漏洞私密披露指南。

---

## 许可协议与使用边界

- **最小可审计 TCB 验证核（`verifier/`）、示例代码（`examples/`）、标准套件（`packages/`）、宿主 SDK（`sdks/`）、MCP 清单（`mcp/`）与基准套件（`benchmarks/`）**：全部采用 **MIT 开源协议**，可自由审计守门人源码、复现 10,000 次对抗测试及所有基准实验。
- **预编译二进制与官方文档**：Copyright © 2026 `unfalltable`，**保留所有权利（All Rights Reserved）**。免费授权个人与团队用于**学习、技术评估、研究、内部非商用原型与公平公开评测**；未经书面授权禁止二次分发二进制、反编译或封装为商业产品/托管服务。详情见 [LICENSE](LICENSE) 与 [TRADEMARKS.md](TRADEMARKS.md)。
- **你编写的安全舱逻辑**：你使用 Infal 构建的所有 `.infal` 业务逻辑归你 100% 所有。
- **核心编译器、虚拟机与 Studio 源码**：公开预览阶段保留在独立私有仓库中维护。
