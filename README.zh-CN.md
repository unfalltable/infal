# Infal `v0.44.0` 公开预览版

**[English](README.md)** | **简体中文**

**Infal** 是一门专门面向 **AI 自主编程与受控执行** 设计的静态可验证、能力沙箱化编程语言——以**单个约 12.7 MB、零外部依赖的可执行文件**发布（运行期无需安装 Rust、LLVM、Python 或 Node.js）。

Infal 以**受控自然语言（中文/英文）**作为第一等语法，源码统一保存为 **`.infal`** 文件——大模型自然读写、人类几秒钟即可审阅；底层通过**确定性编译器直接把自然语言 `#需求`（覆盖标量、列表、字典与 `#数据结构` 结构体）推导为跨函数/跨模块契约与数据库/网络副作用检查**，并内置防弱测试变异门禁、32 层深目录跨文件补丁校验、字节码 FastVM + Cranelift JIT、编译期与运行期双层污点防火墙，以及零参数工作区 MCP 自动发现（`infal.mcp.json`）。

---

## 为什么要做一门新语言？直击 AI 写代码的 4 个真实痛点

让大模型自主写代码、持续改代码时，语法报错从来不是最危险的；真正致命的事故往往发生在**“普通单测全部变绿之后”**：

| AI 编程真实痛点 | 传统开发流程常见后果 | Infal 内置机制（`v0.44.0` 实测可用） |
|---|---|---|
| **1. 跨模块算错公式、结构体/列表边界错漏、外部调用未测异常** | 普通单测全绿，但跨模块计算或结构体字段算错、重复写入仍触发 `net.post`，或从未测试过数据库/网络失败路径。 | 在 `.infal` 里直接用自然语言写 `#需求`（支持**标量、列表、字典与 `#数据结构` 结构体**，如 `算总额：返回 订单的单价 乘以 订单的数量`、`在 重复 中禁止调用 net.post`）。编译器**离线（`--no-ai`）即可自适应分级探测并自动收缩反例、校验跨模块 DB/HTTP 调用顺序，并输出 `externalFailureCoverage` 标出缺失的异常/重复写入测试**。 |
| **2. AI 写错代码又写弱测试，自己骗自己** | AI 把运费公式写错成 `5 + (n-1)*3`（需求是 `*2`），却只测 `0` 和 `1` 件，看到 `100% passed` 就宣布完工。 | `infal progress` / `infal review` 内置模块限定、变更聚焦的 AST 变异充分性门禁与退化输入检测，直接识破弱测试并拦截交付（`BLOCKED`、`WEAK`、`80%`），精确指出逃逸变异体。 |
| **3. 改 A 坏 B，或偷偷改弱旧测试来凑绿灯** | AI 修改公共库后破坏了 5 层目录之外的下游 Web 工程，或者为了通过验证直接削弱已有断言。 | `infal verify-patch` 自动发现最深 **32 层** 上游调用方并在隔离沙箱内完成前后对照验证，阻止断言弱化、重放 Ed25519 签名冻结验收锁，发现任何回归立即原子回滚、磁盘零污染。 |
| **4. 接入外部工具 / MCP 缺少超时与污点防线** | AI 把外部 MCP 返回的不可信内容直接拼进 SQL，或外部工具卡死拖垮整个任务。 | 原生 **MCP 客户端桥**（自动发现兼容 Claude/Cursor `mcpServers` 格式的 `infal.mcp.json`，也支持 `--plugin`）具备独立超时、`#底线` 能力预算与强制 `TAINT_UNTRUSTED` 污点下限，未净化 MCP 输出直拼 `db.exec` 在**编译期（`TAINT_LEAK`）即被拦下**，运行期再加 `PLUGIN_TAINT_BLOCK` 双层兜底。 |

---

## 30 秒开箱实测（零依赖）

1. 从 **[GitHub Releases](https://github.com/unfalltable/infal/releases)** 下载对应平台的 `v0.44.0` 单文件二进制：
   - **Windows x86_64**：`infal-v0.44.0-windows-x86_64.exe`
   - **Linux x86_64**：`infal-v0.44.0-linux-x86_64`
2. 一键运行全部 **4 个可复现演示**：

```bash
infal --version
python scripts/run-demos.py --infal /path/to/infal
```

脚本会在你本机现场跑通 4 组对照实验：
1. **`examples/01-nl-requirement-guard`**：用四行中文 `#需求` 同时约束跨模块 3 参数换算公式与 DB/HTTP 调用次数/顺序/禁止规则；在 `main_buggy.infal` 上，`infal check --no-ai` 一次离线检查同时揪出公式反例与重复 `net.post` 违规。
2. **`examples/02-anti-weak-test`**：存在续件计费 Bug 但自测 `100%` 全绿的 `.infal` 程序——`infal progress` / `infal review` 当场识破弱测试并阻断交付（`BLOCKED`、`80%`、`WEAK`）。
3. **`examples/03-deep-patch-guard`**：修改共享库后破坏 5 层深目录 `web/src/views/time/form/app.infal` 的补丁——`infal verify-patch --apply` 自动发现深层上游回归并拒绝落盘。
4. **`examples/04-mcp-taint-firewall`**：通过工作区 `infal.mcp.json`（标准 `mcpServers` 格式，零 `--plugin` 参数）自动发现并调用外部 stdio MCP Server，随后演示未净化的 `[UNTRUSTED]` MCP 返回值直接拼接 SQL 时在编译期即被静态污点防火墙（`TAINT_LEAK`）阻断。

---

## `.infal` 中文受控自然语言一览

无需写冗长样板测试，直接在 `.infal` 源码里写清业务与外部行为要求（详见 [docs/REQUIREMENT_INFERENCE.md](docs/REQUIREMENT_INFERENCE.md)）：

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
infal check main.infal --no-ai --json  # 类型/效应、多参数需求推导、DB/HTTP 顺序校验与有界符号证明
infal test main.infal --no-ai --json   # 执行 #测试 / #性质 / 确定性能力模拟
infal progress main.infal --json       # 编译器客观计算完成度、未完成占位、变异充分性与阻塞项
infal review main.infal --json         # 面向人类审阅的 1 分钟交付风险卡（权限/导出/测试增量）
infal mcp                              # 启动内置 19 工具 MCP Server，直接接入 Claude Code / Codex / Cursor
```

> **兼容性说明**：所有源码文件统一使用 `.infal`（可执行 Markdown 使用 `.infal.md`）。编译器按文件内容自动识别中文/英文受控自然语言或正交语法，并静默向后兼容历史 `.pons` 文件。

---

## 诚实说明：当前成熟度与明确边界

我们更看重长期口碑而非夸大宣传，以下为 `v0.44.0` 的真实边界：

| 维度 | 当前状态（`v0.44.0` 公开预览版） |
|---|---|
| **发行形态** | **Windows x86_64** 与 **Linux x86_64** 单文件零依赖发行包，无需安装 Rust、LLVM 或 Node.js。 |
| **需求与外部效应验证** | 已支持 1～16 个类型参数，覆盖**标量、列表（`列表<T>`）、字符串键字典（`字典<文本, V>`）与 `#数据结构` 结构体**，支持自适应分级步数探测（`200k → 1.5M → 8M`，累计 8,000 万步 / 4s 护栏）、列表/结构体反例收缩、DB/HTTP 次数/顺序/禁止校验以及 `externalFailureCoverage` 未测试失败/重复路径提示；超限或无有效输入时明确报 `PROBE_BUDGET_EXCEEDED` / `REQUIREMENT_NOT_TESTED` / `NO_VALID_INPUTS`，不假绿放行。 |
| **性能实况** | Cranelift JIT 对密集数值循环加速显著（传感器/寻路类数值负载可超过纯 Python）；但字符串、动态字典、JSON 密集业务逻辑目前仍慢于 Go/Rust/Node，且携带污点与预算追踪开销。 |
| **生态策略（不重复造轮子）** | Infal **不打算**从零复刻 PyPI / npm / crates.io 生态，而是通过**原生 MCP 客户端桥（`infal.mcp.json` 自动发现 / `--plugin`，`mcp-stdio-v1`）**让 `.infal` 程序在超时控制、能力沙箱与编译期+运行期双层污点防火墙下直接复用任意语言的外部 MCP 工具。 |
| **当前明确局限** | • 对超大规模网格/多重循环穷举（如 768 组最高 `256×256` 网格的非 JIT 探测）触发累计护栏（8,000 万步 / 4s）后仍会如实报 `PROBE_BUDGET_EXCEEDED`。<br>• 外部效应验证基于隔离模拟场景，真实数据库事务、网络可达性与多进程并发一致性仍需独立集成测试。<br>• 尚未发布 macOS Apple Silicon（ARM64）与 Linux ARM64 预编译包。<br>• MCP 客户端目前仅支持本地 `stdio` Server（远程 Streamable HTTP/SSE 计划在后续版本补齐）。<br>• 跨模型、跨语言的公开对比基准（`InfalBench`：Infal vs Python/TypeScript）尚待后续独立实验发布。 |

完整后续路线见 [ROADMAP.md](ROADMAP.md)。

---

## 仓库目录导览

- **[`examples/`](examples/README.md)** — 4 个 30 秒可复现的痛点演示，运行 `python scripts/run-demos.py --infal <path>` 一键全部验真。
- **[`docs/REQUIREMENT_INFERENCE.md`](docs/REQUIREMENT_INFERENCE.md)** — 编译期自然语言需求推导、跨模块验证与 DB/HTTP 效应约束完整说明。
- **[`docs/tutorial/`](docs/tutorial/README.md)** — 渐进式 16 章中文教程，**21/21** 可执行 `.infal` 示例均可通过 `python scripts/verify-tutorial.py --infal <path>` 自动跑通。
- **[`packages/`](packages/README.md)** — 可直接引入复用的 `.infal` 标准套件（`web_kit`、`data_kit`、`agent_kit`）。
- **[`ROADMAP.md`](ROADMAP.md)** & **[`SECURITY.md`](SECURITY.md)** — 公开路线图与安全漏洞私密披露指南。

---

## 许可协议与使用边界

- **预编译二进制与官方文档**：Copyright © 2026 `unfalltable`，**保留所有权利（All Rights Reserved）**。免费授权个人与团队用于**学习、技术评估、研究、内部非商用原型与公平公开评测**；未经书面授权禁止二次分发二进制、反编译、或封装为商业产品/托管服务。详情见 [LICENSE](LICENSE) 与 [TRADEMARKS.md](TRADEMARKS.md)。
- **示例代码（`examples/`）与标准套件（`packages/`）**：单独采用 **MIT 协议**，可自由复制、修改与复用。
- **你编写的程序**：你使用 Infal 编写的所有 `.infal` 程序归你 100% 所有。
- **核心编译器与虚拟机源码**：公开预览阶段保留在独立私有仓库中维护。
