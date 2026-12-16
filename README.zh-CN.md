# Infal `v0.53.0` 公开预览版

**[English](README.md)** | **简体中文**

**Infal** 是一门专门面向 **AI 自主编程与受控执行** 设计的静态可验证、能力沙箱化编程语言——以**单个约 11–14 MB、零外部依赖的可执行文件**支持 **Windows `x86_64`、Linux `x86_64` 与 Linux `ARM64` (`aarch64`)** 三平台发布（运行期无需安装 Rust、LLVM、Python 或 Node.js）。

自 **`v0.50+`** 起，Infal 全面收敛为**纯多语言受控自然语言**作为唯一一等对外语法（原生支持**中 / 英 / 日 / 西四语**：`#方法`/`#令`、`#fn`/`#let`、`#関数`/`#定数`、`#funcion`/`#sea`），源码统一保存为 **`.infal`** 文件——大模型紧凑读写（`infal primer --core --lang zh|en|ja|es` <3.6 KB）、人类几秒钟即可审阅；底层通过**确定性编译器直接把 `#需求` / `#req` 推导为 Cranelift JIT 加速的跨模块契约与 DB/HTTP 副作用检查**，并内置多核并发 AST 变异门禁、32 层深目录多文件原子补丁校验、超级指令+内联缓存 FastVM + Cranelift JIT、编译期与运行期双层污点防火墙，以及本地（`stdio`）+ 远程（`Streamable HTTP / SSE`）双模 MCP 客户端桥与离线契约锁 `infal.mcp.lock.json`。

---

## 为什么要做一门新语言？直击 AI 写代码的 4 个真实痛点

让大模型自主写代码、持续改代码时，语法报错从来不是最危险的；真正致命的事故往往发生在**“普通单测全部变绿之后”**：

| AI 编程真实痛点 | 传统开发流程常见后果 | Infal 内置机制（`v0.53.0` 实测可用） |
|---|---|---|
| **1. 跨模块算错公式、结构体/列表边界错漏、外部调用未测异常** | 普通单测全绿，但跨模块计算或结构体字段算错、重复写入仍触发 `net.post`，或从未测试过数据库/网络失败路径。 | 在 `.infal` 里直接用中文 `#需求` 或英文 `#req` 写规则（覆盖**标量、列表、字典与单/多行 `#数据结构`/`#struct`**，支持字符串/可选结果/有界量词谓词与 DB/HTTP 次数顺序约束）。编译器**离线（`--no-ai`）经 Cranelift JIT 加速探测**（`256×256` 网格 768/768 仅 `4.13s` 穷举证明），并支持 `--require-checks external_failure_coverage` 硬门禁。 |
| **2. AI 写错代码又写弱测试，自己骗自己** | AI 把运费公式写错成 `5 + (n-1)*3`（需求是 `*2`），却只测 `0` 和 `1` 件，看到 `100% passed` 就宣布完工。 | `infal progress` / `infal review` 内置**多核并发 AST 变异充分性门禁**（默认 96 变异体，提速 **3.31×**）与退化输入检测，直接识破弱测试并拦截交付（`BLOCKED`、`WEAK`、`80%`），精确指出逃逸变异体。 |
| **3. 改 A 坏 B，或偷偷改弱旧测试来凑绿灯** | AI 修改公共库后破坏了 5 层目录之外的下游工程，或者为了通过验证直接削弱已有断言。 | `infal verify-patch` 支持**多文件原子事务补丁**（`{ "patches": [...] }`），自动发现最深 **32 层** 上游调用方并在隔离沙箱内做前后对照与 Ed25519 签名冻结锁重放，发现任何回归立即原子回滚、磁盘零污染。 |
| **4. 接入外部工具 / MCP 缺少安全防线或拖慢离线 CI** | AI 把外部 MCP 返回的不可信内容直接拼进 SQL，远程端点越权外发，或 CI 环境反复拉起子进程。 | 原生 **本地 `stdio` + 远程 Streamable HTTP/SSE（`mcp-http-v1`，纯 Rust TLS 1.3）** MCP 客户端桥（`infal.mcp.json`）强制受 `#底线：允许域名`、`${ENV_VAR}` 零落盘鉴权头、硬超时与 `TAINT_UNTRUSTED` 污点下限约束（**编译期 `TAINT_LEAK` + 运行期 `PLUGIN_TAINT_BLOCK`**）；配合 `infal caps lock` 生成无密钥 SHA-256 `infal.mcp.lock.json` 实现零子进程离线验证。 |

---

## `v0.50.0` – `v0.53.0` 核心升级

- **纯多语言受控自然语言统一（`v0.50.0`）**：在受控自然语言补齐最后 5 项底层原语（`#特征`/`#实现`、`#监听`/`#取消监听`、`#故障兜底`、`#底线：安全包络`），扩展支持**中 / 英 / 日 / 西 4 种语言**，支持 `#令 可变` / `#let mut` 与 `map.new()` / `list.new()`，默认拒绝已废弃的旧正交大括号语法（`LEGACY_ORTHOGONAL_SYNTAX_REJECTED`，兼容旧文件可显式传入 `--allow-legacy-orthogonal`）。
- **低 Token 多语 Primer 与高频自动修复补丁（`v0.51.0`）**：`infal primer --core --lang zh|en|ja|es` 压缩至 **<3.6 KB**（较完整规范削减 >55%，零旧正交语法），并针对真实盲测高频首轮报错新增 1-hunk 机可执行 `repairPatch`（不可变赋值改 `#可变`/`#let mut`、后置条件误用局部变量改 `返回值`/`result`、无空格中文 `非...` 改 `!`）。
- **FastVM 超级指令 + 单态字段内联缓存 & Cranelift JIT 扩容（`v0.52.0`）**：
  - 新增 `AddIntConst`、`CmpJmp`、`CmpIntConstJmp`、`CmpStrConstJmp`、`MapFieldStrEqJmp` 与算子+`Copy` 融合，结合按 PC 缓存的单态字典字段位置 IC，动态字典/字符串负载 **`orders_8k` 9 次中位耗时由 `6.573 ms` 降至 `3.485 ms`（提速 `1.89×`，最低 `3.193 ms`）**。
  - 扩展 Cranelift `Int64MultiSliceRecord` / `Int64SliceRecord` 支持非空 `MapNew` + 条件 `MapSet` 记录构建、只读局部常量 `List<i64>` 表及 `map.new()`/`list.new()` 直接字节码降低——AI 风格 `jobs_32k` 9 组变体达到 **9/9（`100%`）JIT 命中**（含条件字段与常量阈值表内核耗时由 `18.90 ms` 降至 **`0.15 ms`**，**提速 `125.9×`**，与 `--no-jit` 逐位一致）。
- **持续高并发 `infal serve` + SQLite 耐压验证（`v0.53.0`）**：90 秒持续并发压测（**16 并发客户端、110,132 次混合 SQLite 读写、0 错误、`1,221.4 req/s`、P50 `3.60 ms`、P95 `44.17 ms`、18/18 Prometheus `/metrics` 与 SSE `/_stream` 正常、全 8 租户 SQLite 行数与金额 100% 精确一致**）。

---

## 30 秒开箱实测（零依赖）

1. 从 **[GitHub Releases](https://github.com/unfalltable/infal/releases)** 下载对应平台的 `v0.53.0` 单文件二进制：
   - **Windows `x86_64`**：`infal-v0.53.0-windows-x86_64.exe`
   - **Linux `x86_64`**：`infal-v0.53.0-linux-x86_64`
   - **Linux `ARM64` (`aarch64`)**：`infal-v0.53.0-linux-arm64`
2. 一键运行全部 **4 个可复现演示**：

```bash
infal --version
python scripts/run-demos.py --infal /path/to/infal
```

脚本会在你本机现场跑通 4 组对照实验（跨模块自然语言需求+DB/HTTP 校验、反弱测试变异门禁、5 层深目录跨文件补丁回滚、零参数 `infal.mcp.json` 与编译期 `TAINT_LEAK` 污点防火墙）。

---

## 公开可复现跨模型盲测与性能实测（`InfalBench v2.0`）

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

> **透明披露**：上方 9 任务主表为 `v0.49.0` 基线。在 `v0.53.0`（[`results/v053_head_to_head/report.md`](benchmarks/infalbench/results/v053_head_to_head/report.md)）中，过度压缩 Primer 至 `613–861` Token 引发 `IMMUTABILITY_ERROR`（`37/63`）与 `#end`/`#file:` 误报 `NEEDS_CLARIFICATION`（`8/63`），令首轮 Pass@1 跌至 `5.9%–8.8%`。而在 **`v0.54.0`**（[`results/v054_head_to_head/report.md`](benchmarks/infalbench/results/v054_head_to_head/report.md)，升级质量优先黄金 Primer + `#end`/`#file:` 1-hunk 自动补丁 + 尾冒号宽容 + `./std` 防护；`glm` 24/24、`doubao` 22/24 + 2 组 `tier_c_01` 读超时/账户欠费）严格配对复测中，各项指标全面反超 `v0.53` 与 `v0.49`：**Doubao `infal-nl` 首轮 Pass@1 `0.0% → 88.9%`（终局 `100%`、平均修复 `0.33`、总 Token `56,966` 创历史新低）**、**Doubao `infal-en` `22.2% → 77.8%`（终局 `100%`、修复 `0.33`）**、**GLM `infal-en` `0.0% → 60.0%`（12 题终局 `91.7%` 超过 Python `83.3%`，3 轮演化存活 `90.9%` 超过 Python `72.7%` 与 TS `81.8%`）**、**GLM `infal-nl` `0.0% → 70.0%`**，全 46 组完成任务**隐性错误率 `0.0%`（`0/43`）**、**能力越界拦截 `100%`（`36/36`）**，且 `orders_8k` 实测 **`3.400 ms`**、`jobs_32k` **`0.454 ms`**、`sensor_200k` **`1.217 ms`**（同时顺带发现 2 项 `v0.54.1` 细节：黄金范例中的 `#policy: max_steps 500000` 被照抄导致 8/12 大规模性能压测触发 `BUDGET_EXCEEDED`，以及 Primer 中 `adt.unwrap` 需与 `adt.unwrap_or` 对齐）。`typescript` 组在无 `tsc` 的 Node 24 原生 TS 环境下运行。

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
infal primer --core --lang zh          # 获取紧凑纯受控自然语言规范 (<3.6 KB，支持 zh|en|ja|es)
infal check main.infal --no-ai --json  # 类型/效应、JIT 契约探测、DB/HTTP 顺序校验与有界符号证明
infal test main.infal --no-ai --json   # 执行 #测试 / #性质 / 确定性模拟与外部失败路径覆盖
infal progress main.infal --json       # 编译器客观计算完成度、多核变异充分性与阻塞项
infal review main.infal --json         # 人类 1 分钟交付风险卡（权限/导出/外部失败路径增量）
infal caps lock                        # 将本地/远程 MCP 能力契约冻结为离线 infal.mcp.lock.json
infal serve app.infal --port 4320      # 异步 Tokio + TLS 1.3 + Prometheus /metrics + X-Trace-Id + SSE /_stream
infal mcp                              # 启动内置 19 工具 MCP Server，直接接入 Claude Code / Codex / Cursor
```

---

## 诚实说明：当前成熟度与明确边界

| 维度 | 当前状态（`v0.53.0` 公开预览版） |
|---|---|
| **三平台发行形态** | **Windows `x86_64`**、**Linux `x86_64`** 与 **Linux `ARM64` (`aarch64`)** 单文件零依赖二进制，无需安装 Rust、LLVM 或 Node.js。 |
| **纯多语言受控自然语言** | 全面统一为**中 / 英 / 日 / 西 4 语受控自然语言**（原生覆盖 `#特征`/`#实现`、`#监听`/`#故障兜底`/`#底线：安全包络`、`#需求` 与策略），废弃旧正交大括号语法（`--allow-legacy-orthogonal` 仅作旧文件逃生舱）。 |
| **需求与外部效应验证** | 中英双语 `#需求` / `#req` 覆盖标量、列表、字典与单/多行 `#数据结构`，支持字符串/可选结果/量词谓词、**Cranelift JIT 探测加速**、DB/HTTP 次数顺序禁止规则与 `--require-checks external_failure_coverage` 硬门禁。 |
| **性能与耐压实况** | Cranelift JIT 在数值、多切片与子集 DP 规划负载上实测快于 Python（4×–12×）和 Node 24 V8（1.2×–6×），AI `jobs_32k` 9 组常见写法 100% 命中 JIT；FastVM 超级指令+IC 使动态字典 `orders_8k` 提速 `1.89×`（`3.485 ms`）；90 秒 `infal serve` + SQLite 并发压测 110,132 请求零错误。 |
| **生态策略** | 原生 **本地 `stdio` + 远程 Streamable HTTP/SSE（`mcp-http-v1`，纯 Rust TLS 1.3）** MCP 客户端桥 + 离线 `infal caps lock`，在 `#底线` 域名白名单与编译期+运行期双层污点防火墙下直接复用外部工具。 |
| **当前明确局限** | • **待补跑 `v0.51+` 在线大模型复测**：紧凑 Primer (<3.6 KB) 与高频 `repairPatch` 已离线单测验证，线上多模型 Pass@1/Token 复测待 API 账户续费后更新。<br>• **平台实机验证边界**：Linux ARM64 二进制与原生 ARM64 Cranelift JIT 已在 `qemu-aarch64` 验通（**21/21** 教程 + JIT 冒烟），物理 ARM64 实机多线程复核及 **macOS Apple Silicon (ARM64)** 预编译包尚未完成。<br>• **长期服务耐压边界**：已实测 90 秒单机 SQLite 高并发突刺（110k 请求，RSS 随 7.34 万行无索引 SQLite 表与 WAL 页缓存增长自 `10.8 -> 33.05 MB`）；多小时长稳与有界连接池压测仍待补充。 |

---

## 仓库目录导览

- **[`benchmarks/infalbench/`](benchmarks/infalbench/README.md)** — 公开可复现 **InfalBench v2.0** 评测套件（12 题、8 语言适配器、9 探针、3 性能负载及脱敏实测报告）。
- **[`examples/`](examples/README.md)** — 4 个 30 秒可复现的痛点演示（`python scripts/run-demos.py --infal <path>`）。
- **[`docs/REQUIREMENT_INFERENCE.md`](docs/REQUIREMENT_INFERENCE.md)** — 中英双语自然语言需求推导、JIT 探测与 DB/HTTP 效应约束完整说明。
- **[`docs/tutorial/`](docs/tutorial/README.md)** — 渐进式 16 章教程（**21/21** 纯受控自然语言代码块自动验真）。
- **[`packages/`](packages/README.md)** — 可复用 `.infal` 标准套件（`web_kit`、`data_kit`、`agent_kit`）。
- **[`ROADMAP.md`](ROADMAP.md)** & **[`SECURITY.md`](SECURITY.md)** — 公开路线图与安全漏洞私密披露指南。

---

## 许可协议与使用边界

- **预编译二进制与官方文档**：Copyright © 2026 `unfalltable`，**保留所有权利（All Rights Reserved）**。免费授权个人与团队用于**学习、技术评估、研究、内部非商用原型与公平公开评测**；未经书面授权禁止二次分发二进制、反编译或封装为商业产品/托管服务。详情见 [LICENSE](LICENSE) 与 [TRADEMARKS.md](TRADEMARKS.md)。
- **示例代码（`examples/`）、标准套件（`packages/`）与基准套件（`benchmarks/`）**：单独采用 **MIT 协议**，可自由复制、修改、复现与审计。
- **你编写的程序**：你使用 Infal 编写的所有 `.infal` 程序归你 100% 所有。
- **核心编译器与虚拟机源码**：公开预览阶段保留在独立私有仓库中维护。
