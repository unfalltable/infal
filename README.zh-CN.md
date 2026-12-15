# Infal（脑桥）`v0.42.0` 公开预览版

**[English](README.md)** | **简体中文**

**Infal（脑桥）** 是一门专门面向 **AI 自主编程与受控执行** 设计的静态可验证、能力沙箱化编程语言——以**单个约 12 MB、零外部依赖的可执行文件**发布（运行期无需安装 Rust、LLVM、Python 或 Node.js）。

Infal 采用**双层架构**：上层以**双语受控自然语言（`.pons`，支持中文/英文）**作为第一等编程入口（并保留等价的 `.infal` 正交静态语法），让大模型更自然地读写、人类一分钟内能直接审阅；底层统一编译到**静态类型/效应/污点检查器、有界符号证明、确定性字节码虚拟机 FastVM、Cranelift JIT 与原生 MCP 生态桥**。

---

## 为什么要做一门新语言？直击 AI 写代码的 3 个真实痛点

让大模型自主写代码、持续改代码时，语法报错从来不是最危险的；真正致命的事故往往发生在**“所有测试都绿了之后”**：

| AI 编程真实痛点 | 传统开发流程常见后果 | Infal 内置机制（`v0.42.0` 实测可用） |
|---|---|---|
| **1. AI 写错代码又写弱测试，自己骗自己** | AI 把运费公式写错成 `5 + (n-1)*3`（需求是 `*2`），却只测 `fee(0)==0` 和 `fee(1)==5`，看到 `100% passed` 就宣布完工。 | `infal progress` / `infal review` 内置模块限定、变更聚焦的 AST 变异充分性门禁与退化输入检测，直接识破弱测试并拦截交付（`BLOCKED`、`WEAK`、`80%`），精确指出逃逸变异体。 |
| **2. 改 A 坏 B，或偷偷改弱旧测试来凑绿灯** | AI 修改公共库后破坏了 5 层目录之外的下游 Web 工程，或者为了通过验证直接削弱已有断言。 | `infal verify-patch` 自动发现最深 **32 层** 上游调用方并在隔离沙箱内完成前后对照验证，阻止断言弱化、重放 Ed25519 签名冻结验收锁，发现任何回归立即原子回滚、磁盘零污染。 |
| **3. 接入外部工具 / MCP 缺少安全防线** | AI 把外部 API/MCP 返回的不可信内容直接拼进 SQL 或命令行，或失控循环打爆外部调用预算。 | 原生 **MCP 客户端桥（`--plugin`）** 可把外部 stdio MCP Server 直接挂载进 `.pons` 程序，受 `#底线` 能力白名单、调用预算与强制 `TAINT_UNTRUSTED` 污点防火墙保护，未净化输出直拼 SQL 直接阻断。 |

---

## 30 秒开箱实测（零依赖）

1. 从 **[GitHub Releases](https://github.com/unfalltable/infal/releases)** 下载对应平台的 `v0.42.0` 单文件二进制：
   - **Windows x86_64**：`infal.exe`（约 12.45 MB）
   - **Linux x86_64**：`infal`（约 12.80 MB）
2. 一键运行全部 **3 个可复现演示**：

```bash
infal --version
python scripts/run-demos.py --infal /path/to/infal
```

脚本会在你本机现场跑通 3 组对照实验：
1. **`examples/01-anti-weak-test`**：存在续件计费 Bug 但自测 `100%` 全绿的中文 `.pons` 程序——`infal progress` / `infal review` 当场识破弱测试并阻断交付（`BLOCKED`、`80%`、`WEAK`）。
2. **`examples/02-deep-patch-guard`**：修改共享库后破坏 5 层深目录 `web/src/views/time/form/app.pons` 的补丁——`infal verify-patch --apply` 自动发现深层上游回归并拒绝落盘。
3. **`examples/03-mcp-taint-firewall`**：`.pons` 程序通过 `--plugin` 实时发现并调用外部 stdio MCP Server，随后演示未净化的 `[UNTRUSTED]` MCP 返回值直接拼接 SQL 时被运行时污点防火墙（`PLUGIN_TAINT_BLOCK`）阻断。

---

## `.pons` 中文受控自然语言一览

```pons
#需求 R-001 "首件 5 元，续件每件 2 元，非正数量为 0"，锁定，验证绑定（函数::算运费，测试::测运费）

#方法 算运费，公开，纯函数，参数（件数: 整数），返回 整数
  #如果 件数 小于等于 0
    #返回 0
  #返回 5 + (件数 - 1) * 2

#测试 测运费
  #断言 算运费(0) 等于 0，说明 "空订单免运费"
  #断言 算运费(1) 等于 5，说明 "首件 5 元"
  #断言 算运费(6) 等于 15，说明 "续件每件 2 元"
```

常用 AI 工程闭环命令：

```bash
infal check fees.pons --json      # 静态类型、代数效应、污点与有界符号安全证明
infal test fees.pons --json       # 执行 #测试 / #性质 / 确定性能力模拟
infal progress fees.pons --json   # 编译器客观计算完成度、未完成占位、变异充分性与阻塞项
infal review fees.pons --json     # 面向人类审阅的 1 分钟交付风险卡（权限/导出/测试增量）
infal mcp                         # 启动内置 19 工具 MCP Server，直接接入 Claude Code / Codex / Cursor
```

---

## 诚实说明：当前成熟度与明确边界

我们更看重长期口碑而非夸大宣传，以下为 `v0.42.0` 的真实边界：

| 维度 | 当前状态（`v0.42.0` 公开预览版） |
|---|---|
| **发行形态** | **Windows x86_64** 与 **Linux x86_64** 单文件零依赖发行包，无需安装 Rust、LLVM 或 Node.js。 |
| **已完备核心能力** | 泛型、结构体/枚举 ADT、Trait、闭包、`#延迟`、结构化并发（`task`/`chan`/`sync`）、SQLite WAL、跨进程持租幂等账本（`std.tx`）、Cranelift JIT、19 工具 MCP Server，以及自动验真 **21/21** 通过的 16 章渐进中文教程。 |
| **性能实况** | Cranelift JIT 对密集数值循环加速显著（传感器/寻路类数值负载可超过纯 Python）；但字符串、动态字典、JSON 密集业务逻辑目前仍慢于 Go/Rust/Node，且携带污点与预算追踪开销。 |
| **生态策略（不重复造轮子）** | Infal **不打算**从零复刻 PyPI / npm / crates.io 生态。自 `v0.42.0` 起落地**原生 MCP 客户端桥（`--plugin`，`mcp-stdio-v1`）**，让 `.pons` 程序直接在能力沙箱与污点防火墙下复用任意语言编写的外部 MCP 工具。 |
| **当前明确局限** | • 尚未发布 macOS Apple Silicon（ARM64）与 Linux ARM64 预编译包。<br>• MCP 客户端目前仅支持本地 `stdio` Server（远程 Streamable HTTP/SSE 传输与 `.pons` 声明式 MCP 引入语法计划在 `v0.43`–`v0.44` 补齐）。<br>• 有界符号证明（默认 8,192 状态）只证明类型/效应/污点/除零/栈深安全，**不能替代业务正确性验收**，业务规则仍需依赖测试、变异门禁与签名冻结锁。<br>• 跨模型、跨语言的公开对比基准（`InfalBench`：Infal vs Python/TypeScript）尚待后续独立实验发布。 |

完整后续路线见 [ROADMAP.md](ROADMAP.md)。

---

## 仓库目录导览

- **[`examples/`](examples/)** — 3 个 30 秒可复现的痛点演示（防弱测试变异拦截、5 层深目录补丁防回归、实时 MCP 客户端 + 污点防火墙），运行 `python scripts/run-demos.py --infal <path>` 即可全部验真。
- **[`docs/tutorial/`](docs/tutorial/README.md)** — 菜鸟教程风格的 16 章中文渐进教程，**21/21** 可执行示例均可通过 `python scripts/verify-tutorial.py --infal <path>` 自动跑通。
- **[`packages/`](packages/README.md)** — 可直接引入复用的 `.pons` 标准套件（`web_kit`、`data_kit`、`agent_kit`）。
- **[`ROADMAP.md`](ROADMAP.md)** — 公开版本路线图。
- **[`SECURITY.md`](SECURITY.md)** — 安全漏洞私密披露指南。

---

## 许可协议与使用边界

- **预编译二进制与官方文档**：Copyright © 2026，**保留所有权利（All Rights Reserved）**。免费授权个人与团队用于**学习、技术评估、研究、内部非商用原型与公平公开评测**；未经书面授权禁止二次分发二进制、反编译、或封装为商业产品/托管服务。详情见 [LICENSE](LICENSE) 与 [TRADEMARKS.md](TRADEMARKS.md)。
- **示例代码（`examples/`）与标准套件（`packages/`）**：单独采用 **MIT 协议**，可自由复制、修改与复用。
- **你编写的程序**：你使用 Infal 编写的所有 `.pons` / `.infal` 程序归你 100% 所有。
- **核心编译器与虚拟机源码**：公开预览阶段保留在独立私有仓库中维护。
