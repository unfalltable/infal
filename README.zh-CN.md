# Infal — 面向 AI 时代的全句式受控自然语言编程语言与可验证运行时（`v0.60.0`）

[![Open-Core TCB Verifier CI](https://github.com/unfalltable/infal/actions/workflows/open-core-ci.yml/badge.svg)](https://github.com/unfalltable/infal/actions/workflows/open-core-ci.yml)
[![最小内核与规范: MIT](https://img.shields.io/badge/%E6%9C%80%E5%B0%8F%E5%AE%88%E9%97%A8%E4%BA%BA%E4%B8%8E%E8%A7%84%E8%8C%83-MIT-green.svg)](OPEN_CORE.md)

**[English](README.md)** | **简体中文** | **[最小内核开源边界 (`OPEN_CORE.md`)](OPEN_CORE.md)** | **[943 行守门人公开攻防挑战](challenges/break-the-gatekeeper/README.md)**

**Infal** 是一门面向 AI 时代的**全句式受控自然语言编程语言（`.infal`，原生支持中 / 英 / 日 / 西四语）**与**可验证纯 Rust 生产运行时**——让 AI 自主编写并演进业务与控制程序，让人类无需逐行审计底层代码即可读懂业务意图、核验真实结果并安全上线。全套工具链以**单个约 13–17 MB、零外部依赖、零内置大模型的可执行文件**（及支持签名保险箱热重载与 Cranelift JIT 的 C ABI 动态库 `infal_embed`）原生支持 **Windows `x86_64`、macOS Apple Silicon (`arm64`)、Linux `x86_64` 与 Linux `ARM64` (`aarch64`)** 四平台直接运行。

> **唯一核心定位（应用层为主，向下衔接设备与机器人安全控制）**：Infal 将需求规约（`需求`）、最小权限红线（`底线`）、关键规则、测试与性质验证（`测试`/`性质`）作为编程语言一等公民，覆盖**应用层项目开发**（HTTP/TLS/WebSocket 微服务、SQLite/PG/MySQL/Redis 商业与数据系统、AI Agent 编排、自动化工具）并向下延伸至**设备与机器人安全控制**（`std.bytes` 字节协议与 CRC-32、`std.rt` 固定周期与 `实时统计`、致命连续超期 `实时最大超期次数` + 看门狗、硬安全包络、`监听`/`故障兜底`、UDP/IPC 与 `infal_embed` 宿主嵌入）：
> - **主语言 — 四语全句式受控自然语言（`.infal`，中 / 英 / 日 / 西）**：普通人无需背诵晦涩符号即可读懂业务逻辑与安全承诺，AI 结合黄金 Primer（`infal primer --core --lang zh|en|ja|es`）与 **10 大纯 `.infal` 官方标准套件**（[`packages/`](packages/README.md)）直接组装完整项目。首行声明 `程序：...` / `套件：...` / `program: ...` 即可使用**零 `#` 前缀的全句式受控自然语言**（全链路纯 Rust 确定性解析、零内置大模型，自由散文仍 Fail-Closed 拦截，见 [`examples/10-full-sentence-cnl/`](examples/10-full-sentence-cnl/README.md)）。
> - **可选存量迁移兼容桥 — Python 3 严格子集（`.py -> SafeIR`）**：仅作为存量 Python 团队平滑迁移核心规则的可选兼容桥（`infal new --lang py`，[`examples/09-python-strict-subset/`](examples/09-python-strict-subset/README.md)），编译到同一套 `SafeIR` 验证与运行时内核，支持与 `.infal` 跨模块互导。*（旧 v2 正交语法仅保留用于内部测试兼容，CLI 默认拒绝。）*
> *（诚实边界：Infal 以应用层开发与设备/机器人安全控制为主，不替代无 OS 操作系统内核或硬实时 RTOS 底层中断驱动，也不直接运行未受控的任意第三方 CPython/npm 动态包；外部既有生态通过 MCP、`infal caps wrap-py`/`wrap-node`、Wasm 插件与 `infal_embed` 衔接。）*

```infal
// 全句式受控自然语言示例（v0.60.0 — 零 #、零英文点号 API、零内置大模型）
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

## 架构全景与 AI 可验证交付闭环

<p align="center">
  <img src="docs/assets/v060-architecture-zh.png" alt="Infal v0.60.0 四层端到端架构与可验证交付安全闸" width="100%">
</p>

```mermaid
flowchart LR
  A["AI 编写 .infal<br/>（或 .py 迁移桥）"] --> B["编译期门禁<br/>check · test · mutate"]
  B --> C["风险与影子门禁<br/>L0/L1/L2 消歧 · shadow"]
  C --> D["MIT 943 行守门人<br/>12 不变量 + Ed25519"]
  D --> E["infal serve --vault<br/>M:N 纤程 · OS Netpoller"]
  E -->|"60s 滑窗异常 / PII"| F["毫秒自动熔断回滚<br/>+ auto_regression.infal"]
  F -.->|"回归反例回灌 AI"| A
```

---

## 为什么 AI 时代需要一门新编程语言？Infal 原生拦截的 5 类“测绿后线上事故”

让大模型自主写代码、持续改代码时，语法报错从来不是最危险的；真正致命的事故往往发生在**“普通单测全部变绿之后”**：

| AI 编程真实痛点 | 传统开发流程常见后果 | Infal 内置机制（`v0.57.0` 实测可用） |
|---|---|---|
| **1. 跨模块算错公式、结构体/列表边界错漏、外部调用未测异常** | 普通单测全绿，但跨模块计算或结构体字段算错、重复写入仍触发 `net.post`，或从未测试过数据库/网络失败路径。 | 在 `.infal` 里直接用中文 `#需求` 或英文 `#req` 写规则（覆盖**标量、列表、字典与单/多行 `#数据结构`/`#struct`**，支持字符串/可选结果/有界量词谓词与 DB/HTTP 次数顺序约束）。编译器**离线（`--no-ai`）经 Cranelift JIT 加速探测**（`256×256` 网格 768/768 仅 `4.13s` 穷举证明），并支持 `--require-checks external_failure_coverage` 硬门禁。 |
| **2. AI 写错代码又写弱测试，自己骗自己** | AI 把运费公式写错成 `5 + (n-1)*3`（需求是 `*2`），却只测 `0` 和 `1` 件，看到 `100% passed` 就宣布完工。 | `infal progress` / `infal review` 内置**多核并发 AST 变异充分性门禁**（默认 96 变异体，提速 **3.31×**）与退化输入检测，直接识破弱测试并拦截交付（`BLOCKED`、`WEAK`、`80%`），精确指出逃逸变异体。 |
| **3. 改 A 坏 B，或偷偷改弱旧测试来凑绿灯** | AI 修改公共库后破坏了 5 层目录之外的下游工程，或者为了通过验证直接削弱已有断言。 | `infal verify-patch` 支持**多文件原子事务补丁**（`{ "patches": [...] }`），自动发现最深 **32 层** 上游调用方并在隔离沙箱内做前后对照与 Ed25519 签名冻结锁重放，发现任何回归立即原子回滚、磁盘零污染。 |
| **4. 接入外部工具 / MCP 缺少安全防线或拖慢离线 CI** | AI 把外部 MCP 返回的不可信内容直接拼进 SQL，远程端点越权外发，或 CI 环境反复拉起子进程。 | 原生 **本地 `stdio` + 远程 Streamable HTTP/SSE（`mcp-http-v1`，纯 Rust TLS 1.3）** MCP 客户端桥（`infal.mcp.json`）强制受 `#底线：允许域名`、`${ENV_VAR}` 零落盘鉴权头、硬超时与 `TAINT_UNTRUSTED` 污点下限约束（**编译期 `TAINT_LEAK` + 运行期 `PLUGIN_TAINT_BLOCK`**）；配合 `infal caps lock` 生成无密钥 SHA-256 `infal.mcp.lock.json` 实现零子进程离线验证。 |
| **5. 多轮推进需求漂移、人类看不清进度、模棱两可不知何时停手** | 几轮迭代后 AI 悄悄改掉原始目标、擅自加戏写无关导出函数、改坏已达标功能，却只报“大概 90% 完成了”，人类看不到真实可运行结果。 | **`infal goal`** 将人类原始需求冻结为签名总账（`infal.goals.json` + Ed25519/SHA-256 `infal.goals.lock.json`），逐条输出离散状态（`NOT_STARTED` / `IN_PROGRESS` / `SELF_TEST_ONLY` / `REGRESSED` / `VERIFIED`）、精确 `X / N` 进度与 `remainingWork[]`；自动审计 **6 类 AI 漂移**（篡改删除、弱化绑定、擅自加戏、乱改已达标函数、触犯禁区、功能回归）；并通过 InfalVM 实时执行每条需求的 `showcaseCalls` 输出**人类 1 分钟可读成果确认单**与硬停机总闸（`COMPLETE_READY_TO_STOP` / `INCOMPLETE` / `DRIFT_BLOCKED`）。 |

---

## `v0.60.0` 核心发布：全句式自然语言、M:N 虚拟线程、事件驱动 Netpoller、机器人实时控制与生产运维加固

<p align="center">
  <img src="docs/assets/v060-safety-robotics-zh.png" alt="Infal v0.60.0 AI 安全治理、混沌攻防战绩与机器人实时控制实测" width="100%">
</p>

- **零 `#` 全句式受控自然语言、类型化 `字典<整数/布尔, V>`、10 大官方套件与双标杆应用**：首行声明 `程序：...` / `套件：...` / `program: ...` 即可使用零 `#`、零英文点号标准库动词的全句式自然语言（含带空格 `否则 如果 ... 则` / `else if ...` 精确解析及 `否则` 尾随非法条件 Fail-Closed 拦截），原生支持 `字典<整数, V>` 与 `字典<布尔, V>`（字面量 `{10: "十", -2: "负二"}` / `{真: 1, 假: 0}`、按数值/布尔排序的 `键列表`/`值列表`/`条目列表` 与类型化 `遍历 键 在 字典 中`），100% 纯 Rust 确定性解析、零内置大模型，自由散文仍 Fail-Closed 拦截——全部 **10 大官方套件**（`web_kit`、`data_kit`、`agent_kit`、`auth_kit`、`ledger_kit`、`webhook_kit`、`schedule_kit`、`obs_kit`、`control_kit`、`robotics_bus_kit`）、**Demo 10（`examples/10-full-sentence-cnl/`）**、**一号标杆应用 Demo 11（[`examples/11-opc-order-and-control-hub/`](examples/11-opc-order-and-control-hub/README.md)，`PROVED`、`27/27` 全通）** 与 **二号标杆应用 Demo 12（[`examples/12-robotics-closed-loop-sim/`](examples/12-robotics-closed-loop-sim/README.md)，`PROVED`、`14/14` 全通 + 50 Hz 实时 UDP 刚体/热模型闭环仿真器）** 均已在 release 二进制上实测通过。
- **生产运维、REST/可观测性与存储后端加固（`infal-serve` + `infal-std` + `infal-cap-store`）**：
  - **REST 动词 + W3C `traceparent` + 纯 Rust Gzip + 优雅停机（`infal-serve`）**：完整支持 `GET`/`POST`/`PUT`/`PATCH`/`DELETE`/`OPTIONS` 与 REST 路径 ID 路由（`/api/<fn>/<id>` 自动按首参类型绑定）、W3C `traceparent` 解析与子 `spanId` 全链路透传（响应头与 JSON `--access-log`）、纯 Rust RFC 1952 Gzip 自动响应压缩（`Accept-Encoding: gzip` 且响应体 `>= 1024 B`）、直跑与 `--vault` 双模式严格隔离 `--sandbox`/`--data` 沙箱目录、`SIGTERM`/`SIGINT` 立即关闭空闲 Keep-Alive 并排空在途请求（`--drain-timeout`/`--host`/`--workers`/`--web`）、Kubernetes `GET /readyz` / `/_infal/ready`（排空期返回 `503`）与 Prometheus 指标。
  - **PG / MySQL / Redis 连接池与低内存 SQLite WAL 幂等账本**：健康探测移出全局互斥锁（60s 空闲 TTL / 600s 最大生命周期 / 全局 64 闲置上限 / 死连接驱逐重连）；`std.tx` 幂等账本与 `cap-sqlite` 统一采用 `512 KB` 有界页面缓存（`mmap_size=0` / `wal_autocheckpoint=200` / `journal_size_limit=4MB`，O(1) 主键索引 SQLite WAL，实测 `2,000 键 / 4,000 次原子写入` 仅 `443 ms`、重放 `0 ms`，并保持历史 `.json` 账本及 `infal tx audit/migrate` 兼容）。
- **无染色 M:N 虚拟线程（`VmFiber`）+ 100% 网络与数据库客户端事件驱动 OS Netpoller（`epoll` / `kqueue` / `WSAPoll`）**：
  - `task.spawn` 将轻量用户态虚拟线程（每纤程 ~2–5 KB、512 步抢占式时间片、零 `async`/`await` 函数染色）复用到进程级惰性共享 `FiberScheduler::global()`（`M = CPU 核数, 2..=16` 个 OS 载体线程，HTTP 处理期零 OS 线程反复创建销毁）——实测 **10,000 并发虚拟线程 `143 ms`**、**2,000 并发 40ms 休眠 `82 ms`**、**300 嵌套通道/select 纤程 `8 ms`**。
  - 独立 OS Netpoller（Linux `epoll` / macOS `kqueue` 基于 `mio 1.0.3`，Windows 原生 `WSAPoll`）现已覆盖**全部进出站网络与数据库客户端栈**：入站 TCP/UDP/WS/HTTP 与非阻塞出站 **TCP、HTTP、TLS 1.3/1.2（纯 Rust sans-I/O `rustls` `net.tls_connect` + IP/`localhost` `https://`）、`redis.*` RESP2/RESP3（`redis://` + `rediss://`）、`pg.*` PostgreSQL v3.0（明文 + TLS 1.3 + MD5/SCRAM-SHA-256）及 `mysql.*` MySQL/MariaDB v10（文本 + 二进制预处理）**，等待期占用 **0 载体线程与 0 `BlockingPool` 线程**——实测 **1,001 并发长连接 TCP 纤程（`1,718 ms`）**、**160 并发出站 `net.get`（`90 ms`）**、**128 并发 TLS 1.3 握手（`0.60 s`）**、**128 并发 `redis.*` RESP3（`0.10 s`）**、**128 并发 `pg.*` v3.0（`0.07 s`）** 与 **128 并发 `mysql.*` v10 二进制预处理（`0.19 s`，均突破 64 线程阻塞池 2×）**；release 二进制（`16.88 MB`）一号标杆 **60 秒 24 并发隔离浸泡实测 `111,777` 请求（`1,858.6 req/s`、`P50 = 9.09 ms`、`P95 = 20.53 ms`、`P99 = 48.61 ms`、`213,504` M:N 虚拟线程、`0` 错误、稳态 RSS 走平于 `44–46 MB` / 终值 `46.41 MB`、句柄 `187 -> 178`、`17.3 ms` 优雅停机）**。
- **机器人实时控制链路深化与二号标杆 50 Hz 物理仿真**：
  - 虚拟线程内 `等待周期`（`rt.wait_period`）采用非阻塞粗休眠 + 末段微秒自旋（200 Hz 实测 `0` 超期、`1 µs` 均抖动、`38 µs` 最大抖动；[`examples/12-robotics-closed-loop-sim/`](examples/12-robotics-closed-loop-sim/README.md) 50 Hz 实时 UDP 闭环在 release 二进制上实测 **`189/189` 帧 IEEE CRC-32 零误码、`0` 周期超期、非 RTOS Windows 均抖动 `15 µs` / 最大抖动 `1,895 µs`**，覆盖 0°→91.15° 阶跃跟踪、95°C 热失控急停衰减与传感器心跳冻结急停，并附带 HTML5 Canvas 实时可视化控制台）。
  - 内置 `实时统计`（`rt.stats`）、不可捕获致命护栏 `实时最大超期次数`（`rt.max_overruns` -> `RT_DEADLINE_OVERRUN` 触发 `故障兜底` 急停）、真实休眠超调计入超期统计，以及 `control_kit` 形式化验证的 `一阶低通滤波`/`安全急停衰减`/`校验心跳新鲜度`。
- **对抗混沌压测（10 个真实 Bug 闭环修复）、禁止整数溢出宪法、MySQL 8 RSA-OAEP/TLS 1.3 与深度验证**：
  - **可选严格算术宪法（`底线：禁止整数溢出` / `#policy: checked_overflow`）**：关闭常量折叠与 VM 运行时的静默 `i64` 回绕（溢出立即触发 `ARITHMETIC_OVERFLOW`），已在一/二号标杆默认启用，并借此当场暴露修复了 `billing_domain.infal`、`control_kit` 与 `data_kit` 中的 3 处真实溢出契约反例。
  - **10 个真实混沌故障修复与回归锁死**：修复高并发退款双花（`BEGIN IMMEDIATE` + 原子条件 `UPDATE`）、多纤程合作式 `db.begin` 排队/事务归属隔离（`DB_TX_BUSY_BY_FIBER`/`DB_TX_NOT_OWNED`）与子纤程异常退出自动回滚、HTTP 响应体 `Content-Length`/分块截断/TCP RST/8 MiB 上限校验、RFC 6455 分片 WebSocket 与夹杂 Ping 帧重组、`--rollback-on-errors` 60 秒滑动窗口与零依赖嵌入式 PII/密钥响应扫描、孤立/重复 `否则` 分支编译期 Fail-Closed 拦截、**MySQL 8 `caching_sha2_password` 完整认证 RSA-OAEP-SHA1（非 TLS `0x04 -> 0x02 -> PEM -> OAEP-SHA1`）与原生 `SSLRequest` TLS 1.3 升级（`mysqls://` / `?sslmode=require`）**，以及 `rt.wait_period` 真实休眠超时超期计数。
  - **Ubuntu 24.04 Linux `x86_64` 真实 Docker 数据库、三库盘中重启自愈、12/12 演示、24 小时连续浸泡与 `infal_embed` 实测**：经由 Linux `epoll` OS Netpoller 直连真实 Docker 数据库引擎实测全通——**MySQL `8.4.13`**（冷启动未缓存 `caching_sha2_password` 走 RSA-OAEP-SHA1、`tx_rollback`/`tx_commit`、`pooled=true`、`REQUIRE SSL` 非 TLS 拒绝 + `SSLRequest` TLS 1.3 及 72 并发 TLS M:N 纤程 `72/72` 写查耗时 `1,485 ms`）、**MariaDB `11.8.10`**（二进制预处理 + 连接池复用）、**PostgreSQL `16.15`**（SCRAM-SHA-256 明文与 TLS 1.3、`tx_rollback`/`tx_commit`、`pooled=true` 及 72 并发 TLS 纤程 `72/72` 耗时 `671 ms`）与 **Redis `7`**（AUTH 明文与 TLS 1.3、`pooled=true` 及 72 并发 TLS 纤程原子计数 `counter=72` 耗时 `107 ms`），三类表/前缀防火墙（`MYSQL_TABLE_DENIED`/`PG_TABLE_DENIED`/`REDIS_KEY_PREFIX_DENIED`）均不可捕获硬拦截；**三库盘中强杀重启自愈实测**（在 `infal serve` 活跃连接池下执行 `docker restart -t 1` 同时重启 PG 16 + MariaDB 11 + Redis 7 -> 锁外驱逐全部死连接并透明重连 `pooled=False/False/False`，下一请求 **`227.2 ms`** 返回精确 `HTTP 200 OK`、零崩溃，后续请求立即恢复池化复用 `True/True/True`）；同机 **12/12 演示与 10/10 套件 `12 s` 全通**，一号标杆 **30 秒 24 并发 Linux 浸泡 `36,906` 请求（`1,222.9 req/s`、`P50 = 15.05 ms`、`P95 = 40.95 ms`、`71,264` 纤程、`0` 错误、句柄 `74 -> 50`、`32.8 ms` 优雅停机）**；**24 小时（`86,400.62 s`）Ubuntu 24.04 双负载不间断实时浸泡完整收官（[`docs/SOAK_24H_UBUNTU_REPORT.md`](docs/SOAK_24H_UBUNTU_REPORT.md)）：累计真实处理 `4,711,516` 次请求、`0` 错误**（OPC 中枢 `2,844,788` 请求 / `6,806,752` M:N 纤程 / `709,032` 幂等去重 / `568,049` 拦超退 / `P95` 中位数 `4.02 ms` / 终值 RSS `57.44 MB` / FD 恒定 `36` / `32.1 ms` 排空 + PG16+Redis7 双库 `1,866,728` 请求 / `100.0%` 连接池复用 / `P95` 中位数 `6.12 ms` / 终值 RSS `15.71 MB` / FD 恒定 `26` / `15.8 ms` 排空）；**Windows（`14.58 MB` `.dll`）与 Linux（`12.03 MB` `.so`）双平台 `v0.60.0` `infal_embed` C ABI 动态库**均已通过 Python `ctypes` SDK（`sdks/python/infal_embed.py`）端到端验通（含 `底线：禁止整数溢出` `VM_TRAPPED` 拦截）。
  - **深度 SIL、JIT 差分模糊、无 Rust 洁净室与外部盲测 AI 闭环**：实测 **2 自由度非线性 RK4 机械臂 SIL**（50 Hz 跟踪 `88.65°` / 目标 `90°`、92°C 急停、0 坏 CRC / 0 越界力矩）、**6 线程 CPU+磁盘满载下 100 Hz 抖动**（`P50 = 0 µs`、`P95 = 0 µs`、`P99 = 43 µs`、`Max = 1,657 µs`、`avg = 4 µs`）、**150 程序 × 25 次热调用（`3,750` 次）Cranelift JIT 对照 `--no-jit` 差分模糊测试**（`0` 分歧，耗时 `2.33 s`）、`std.decimal` 128 位精度与 PII 污点测试（`6/6`）、剥离 Rust 环境的单文件洁净室 CLI 全流程、`infal lsp` 10 文件 + 30 次畸形编辑压测（`P95 = 2.7 ms`、`0` 崩溃），以及**完全隔离的外部盲测 AI 构建者**（仅凭 CLI 文档零源码独立开发 4 文件多模块工单/十进制计费/SQLite/Webhook 服务：首轮编译 `0` 错、`5/5` 单测、`95.8%` 变异杀伤率、实机 HTTP 200 OK）——其反馈的 4 项工具链摩擦已全部收口（`infal spec --ebnf` 首段切换为全句式 CNL 语法、`infal doc` 单文件传递追踪引入模块与中文能力、`infal fmt` 规整制表符与多余空行，以及 `infal check` 静态预警未校验导出参数 `EXPORT_UNTRUSTED_CONTROL_FLOW_WARNING` / `EXPORT_UNTRUSTED_SINK_WARNING`）。

## 历史里程碑：`v0.59.0`（可选存量 Python 3 严格子集迁移桥）

- **可选存量 Python 3 迁移兼容桥（`.py -> SafeIR`）**：面向需要把既有 Python 核心规则平滑迁入 Infal 的团队，提供纯 Rust Python 3 严格子集（`@dataclass`、`Enum`、`Protocol`、`policy(...)`、`@requires`/`@ensures`、`Sensitive[str]`、推导式、`match/case`、`try/except`、`with defer():`、`def test_*`、`@property`），编译到同一套 `SafeIR` 与 `.ibc` 字节码并与 `.infal` 跨模块互导。
- **动态逃逸语法编译期 Fail-Closed 拦截（`PY_SUBSET_REJECTED`）**：静态拒绝 `eval`/`exec`/`compile`/`getattr`/`open`/`import os`/`requests`/`subprocess`/`socket`/`sqlite3`/`ctypes`/`pickle`/`global`/`yield`/`async`/`*args`/`**kwargs`/`sorted(..., key=...)`。
- **迁移工具链与全门禁对齐**：提供 `infal primer --lang py`、`infal new <dir> --lang py`、缩进安全 `infal fmt`、Cranelift JIT 与 **Demo 9（`examples/09-python-strict-subset/`）**。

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

1. 从 **[`v0.60.0` 预发布页（Windows & Linux `x86_64`）](https://github.com/unfalltable/infal/releases/tag/v0.60.0)** 或 **[`v0.59.0` Latest（四平台全量，含 macOS `arm64` 与 Linux `ARM64`）](https://github.com/unfalltable/infal/releases/latest)** 下载预编译单文件二进制 *（`v0.60.0` 待补齐 `macos-arm64` 与 `linux-arm64` 后切为 `Latest`）*：
   - **Windows `x86_64`**（`v0.60.0`）：`infal-v0.60.0-windows-x86_64.exe` + `infal_embed-v0.60.0-windows-x86_64.dll`
   - **Linux `x86_64`**（`v0.60.0`）：`infal-v0.60.0-linux-x86_64` + `libinfal_embed-v0.60.0-linux-x86_64.so`
   - **macOS Apple Silicon (`arm64`) / Linux `ARM64`**（`v0.59.0` Latest）：`infal-v0.59.0-<platform>` + `libinfal_embed-v0.59.0-<platform>`
   - 校验文件：`SHA256SUMS.txt` *（无需下载闭源二进制也可直接从源码跑 `cd verifier && cargo test --locked --release` 审计 MIT 开源准入核）*
2. 一键运行全部 **12 个可复现演示** *（`v0.60.0` 二进制约 11–12 秒跑通全部 12/12 含全句式 CNL、10 大官方套件、一号标杆中枢与二号 50 Hz 机器人物理仿真；`v0.59.0` 跑通 Demo 1–9）*：

```bash
infal --version
infal primer --core --lang zh   # 主语言：四语全句式受控自然语言 Golden Primer（zh|en|ja|es）
infal new my-app                # 一键创建可验证 .infal 工程
python scripts/run-demos.py --infal /path/to/infal
```

脚本会在你本机现场跑通 12 组对照实验（跨模块自然语言需求+DB/HTTP 校验、反弱测试变异门禁、5 层深目录跨文件补丁回滚、零参数 `infal.mcp.json` 与编译期 `TAINT_LEAK` 污点防火墙、项目级需求宪法冻结与 6 类漂移拦截、`infal caps wrap-py` 一键包装现有 Python 库防 SQL 注入、V2.1 实时 MCP 协同消歧双态门禁、`v0.58.0` 生产签名保险箱 + `infal shadow` 影子流量拦截回归 + 原子秒级回滚、`09-python-strict-subset` Python 3 严格子集全链路、**`10-full-sentence-cnl` 全句式无 `#` 自然语言与 10 大统一官方套件验真**、**`11-opc-order-and-control-hub` 一号标杆 OPC 中枢** 以及 **`12-robotics-closed-loop-sim` 二号标杆 50 Hz 机器人闭环物理仿真 + `hil_bridge.py` Linux SocketCAN `vcan0` 实测**）；另新增交互式示范 **[`13-voice-ai-robot-brain`](examples/13-voice-ai-robot-brain/README.md)**（小爱式语音 AI 大脑 + 云端大模型现场生成 `.infal` + Ed25519 签名技能库跨物体 0ms 复用 + 红队伪造/磁盘篡改/运行期故障兜底急停拦截 + `RoArm-M2-S` 原生 HTTP 直控，附 12 项全自动红队回归测试 `test_suite_demo13.py` **`12/12` 全通**）。

<p align="center">
  <img src="docs/assets/demo13-voice-ai-robot-zh.gif" alt="Infal Demo 13 语音 AI 大脑、签名技能库复用与故障兜底急停 5 步实机演示动图" width="100%">
</p>

---

## 公开可复现跨语言对照与跨模型盲测（含 `v0.60.0` 实测数据看板）

<p align="center">
  <img src="docs/assets/v060-benchmarks-zh.png" alt="Infal v0.60.0 性能、高并发 Netpoller、跨系统浸泡与真实数据库实测看板" width="100%">
</p>

### `v0.57.1` 五语言四大支柱综合对照评测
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

## `.infal` 全句式受控自然语言一览

```infal
程序：传感器换算与上报示例
底线：允许表 readings
底线：允许域名 example.invalid

定义方法 换算读数，纯函数，接收（读数 为 整数，偏差 为 整数，倍率 为 整数），返回 整数
  前置：倍率 至少 1 且 读数 至少 -10000 且 读数 至多 10000，说明 "倍率为正且读数在量程内"
  返回 (读数 减去 偏差) 乘以 倍率

测试 换算公式正确
  断言 换算读数(9, 2, 3) 等于 21，说明 "换算结果应为 (9-2)*3=21"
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

| 维度 | 当前状态（`v0.60.0` — 受控生产预览版） |
|---|---|
| **精准定位（是什么 / 不是什么）** | **是什么**：一门面向 AI 时代的**全句式受控自然语言编程语言（`.infal`，中/英/日/西四语）与可验证运行时**，以应用层项目开发（HTTP/WS 服务、商业与数据系统、AI Agent、自动化工具）为主并向下延伸至设备与机器人安全控制（`std.bytes`、`std.rt`、硬安全包络、`infal_embed`），内置 M:N 虚拟线程、OS Netpoller、形式化验证、污点防火墙、协同消歧、签名回滚保险箱与零代码交付台。<br>**不是什么**：不是无 OS 操作系统内核或硬实时 RTOS 底层中断语言，也不直接运行未受控的任意第三方 CPython/npm 动态包（外部生态通过 MCP、`infal caps wrap-py`/`wrap-node`、Wasm 与 `infal_embed` 桥接）。 |
| **核心类型与运行时事实** | 纯 Rust 编译器、FastVM（含无染色 M:N 虚拟线程 + OS `epoll`/`kqueue`/`WSAPoll` Netpoller）与 Cranelift JIT；采用标准 **64 位有符号整数 `i64` / IEEE-754 `f64` / 128 位十进制 `std.decimal`**、常规惰性 `if`/`else` 分支求值、原生 Rust UTF-8 字符串（`str`）、确定性步数与内存配额，**零内置本地大模型**。*（注：Infal 为独立纯 Rust 工具链，与 HVM2/Bend 等交互组合子语言完全无关。）* |
| **四平台发行形态** | **Windows `x86_64`**、**macOS Apple Silicon (`arm64`)**、**Linux `x86_64`** 与 **Linux `ARM64` (`aarch64`)** 四平台原生编译验证的单文件零依赖二进制（`~13–17 MB`）+ 可嵌入动态库 `infal_embed`。 |
| **语言形态与迁移桥** | **主语言**：中 / 英 / 日 / 西 4 语全句式受控自然语言（`.infal`），配套 **10 大统一官方标准套件**（`web_kit`、`data_kit`、`agent_kit`、`auth_kit`、`ledger_kit`、`webhook_kit`、`schedule_kit`、`obs_kit`、`control_kit`、`robotics_bus_kit`）。<br>**可选存量迁移桥**：Python 3 严格子集（`.py -> SafeIR`，编译期 Fail-Closed `PY_SUBSET_REJECTED`），用于存量 Python 团队平滑迁入同一套验证与运行时内核。*（旧 v2 正交语法仅保留用于内部测试兼容。）* |
| **验证、协同消歧与生产保险箱** | 中英双语 `#需求`/`#req` + **项目级需求宪法（`infal goal`）** + **V2.1 静态 L0/L1/L2 风险底线与协同消歧（`infal clarify`）** + **脱敏 `--record-traffic` + `infal shadow` 影子回放、Ed25519 签名自动回滚保险箱（`infal vault` / `infal serve --vault`）、零代码交付台（`infal studio`）与 MIT 开源 943 行最小 TCB 验证核（[`verifier/`](verifier/README.md)）**。 |
| **并发、性能与实时控制实况** | **M:N 虚拟线程与 100% 网络/数据库 Netpoller（`main`）**：10,000 并发虚拟线程 **`143 ms`**、2,000 并发 40ms 休眠 **`82 ms`**、1,001 并发长连接 TCP 纤程 **`1,718 ms`**、160 并发出站 `net.get` **`90 ms`**、128 并发 TLS 1.3 握手 **`0.60 s`**、128 并发 `redis.*` RESP3 **`0.10 s`**、128 并发 `pg.*` v3.0 **`0.07 s`**、128 并发 `mysql.*` v10 二进制 **`0.19 s`**（0 载体/阻塞池占用）；`infal serve` Keep-Alive **`25,190 req/s`**；一号标杆 60 秒 24 并发 release 浸泡 **`111,777` 请求 / `1,858.6 req/s`（`P95 = 20.53 ms`、稳态 RSS `44–46 MB`、`0` 错误）**；**Ubuntu 24.04 连续 24 小时（`86,400.62 s`）双负载浸泡 [`4,711,516` 请求、`0` 错误、RSS 走平 `57.44 MB`/`15.71 MB`、FD 恒定 `36`/`26`、PG16+Redis7 100% 池化](docs/SOAK_24H_UBUNTU_REPORT.md)**；高并发秒杀 **`354.4 ms`（0 超卖）**；200 Hz 实时控制环 **`1 µs` 均抖动 / `38 µs` 最大抖动（0 超期）** + 致命 `RT_DEADLINE_OVERRUN` 急停。Cranelift JIT **4/4 计算负载全线快于 Python 3.14（`4.83×`–`13.0×`）**；Linux 5 分钟压测 `141,032` 次零错误。 |
| **生态策略** | 原生 **本地 `stdio` + 远程 Streamable HTTP/SSE** MCP 桥 + 一键 **`infal caps wrap-py`/`wrap-node`** + 纯 Rust **`wasmi` WebAssembly 沙箱（`47.8 µs/次`）** + 反向嵌入 **`infal_embed`**（支持签名 PBC/Vault 12 不变量验签、热重载与 Cranelift JIT，附 C/Python/Node SDK）+ 池化 **PostgreSQL/MySQL/Redis** + **27 工具内置 MCP Server**（[`mcp/server.json`](mcp/server.json)）。 |
| **生产可用阶段与当前明确局限** | • **当前阶段（受控生产预览版）**：已可用于受控场景灰度/小规模上线（如 `infal serve --vault` 承载高风险计费/风控/规则服务、OPC/个人在线服务参考 [`examples/11-opc-order-and-control-hub/`](examples/11-opc-order-and-control-hub/README.md)、硬件急停之上的机器人上层闭环控制参考 [`examples/12-robotics-closed-loop-sim/`](examples/12-robotics-closed-loop-sim/README.md)）；**尚未达到全领域通用 GA**（不适用于大型多人分布式系统或无硬件急停兜底的高危底层伺服环）。<br>• **最小内核开源 vs 编译器私有**：**943 行最小 TCB 验证核与 10,000 次 Fuzzer（[`verifier/`](verifier/README.md)）** 及全部基准、12 个演示、10 大套件、`scripts/soak_test.py` 与 SDK 均已 **MIT 开源**；核心编译器/VM/Studio 源码在预览期暂留私有仓库，尚未完成付费第三方安全审计、目标主机 7×24 多日连续浸泡，以及商业代码签名证书配置（CI 签名钩子已就绪，发版前请核对 `SHA256SUMS.txt`）。<br>• **已实测 vs 尚未实测的外部环境**：`v0.60.0` 已在 Ubuntu 24.04 Linux `x86_64` 真实 Docker 环境下经 `epoll` Netpoller 实测通过 PostgreSQL `16.15`（SCRAM-SHA-256 明文与 TLS 1.3）、MySQL `8.4.13`（冷启动 `caching_sha2_password` RSA-OAEP-SHA1 与 `SSLRequest` TLS 1.3）、MariaDB `11.8.10` 与 Redis `7`（AUTH 明文与 TLS 1.3）各 72 并发纤程全通（`72/72` 零错误）、**三库盘中强杀重启自愈（`227.2 ms` 自动驱逐死连接重连与恢复池化、零崩溃）**、Linux 12/12 演示、30 秒 24 并发浸泡（`36,906` 请求零错误），以及 Windows/Linux `infal_embed` v0.60 Python `ctypes` C ABI 实测；尚未覆盖的外部边界包括多节点云数据库高可用主备切换集群、真实物理 CAN/RS-485 机械臂硬件在环（HIL）、7×24 多日无人值守浸泡及商业代码签名证书。<br>• **技术边界**：阻塞式 **域名 DNS 解析、本地文件 `fs.*`、子进程 `proc.*` 与原生 `ffi.*`** 调用共享 64 线程 `BlockingPool`（全部进出站网络与数据库客户端栈——TCP、UDP、WebSocket、IP/`localhost` HTTP 与 TLS 1.3/1.2 `https://`、`redis://`/`rediss://`、`pg.*` v3.0 与 `mysql.*` v10 明文/TLS——均已走事件驱动 OS Netpoller，占 0 阻塞池线程）；`Map` 键支持 `文本`/`整数`/`布尔`（浮点与结构体按设计仍禁止作键）；`std.tx` 幂等账本默认使用 `512 KB` 有界缓存 O(1) SQLite WAL 索引后端（历史 `.json` 账本仍保持 Fail-Closed 兼容）；自动熔断回滚保护无状态代码版本切换，无法自动逆转已提交的外部写入/打款；纯 CPU 微内核仍慢于 Go/Rust AOT。 |

---

## 仓库目录导览

- **[`OPEN_CORE.md`](OPEN_CORE.md)** & **[`LICENSE-MIT`](LICENSE-MIT)** — 最小内核开源架构与清晰的双许可边界说明（MIT 开源范围 vs 闭源预览二进制边界）。
- **[`verifier/`](verifier/README.md)** — **MIT 开源 943 行最小可审计 TCB 守门人（`infal-ir` + `infal-verify` CLI + `15/15` 红队 & `10,000` 次 Fuzzer）**——零编译器/VM 依赖，`cd verifier && cargo test --locked --release` 一秒复现。
- **[`spec/`](spec/README.md)** — **MIT 开源正式协议规范**（`IBC_FORMAT.md` `.ibc.json` 字节码协议 + 机读 `infal-spec.json` 与 `infal-nl-spec.json`）。
- **[`challenges/`](challenges/README.md)** — 两大 5 分钟公开靶场：**[挑战 A：打穿 943 行 MIT 守门人](challenges/break-the-gatekeeper/README.md)**（`./verify.sh` / `.\verify.ps1` 一键核验真实 Ed25519 签名字节码产物）与 **[挑战 B：自带 AI 盲跑 3 道真实生产题](challenges/ai-production-showdown/README.md)**（用你自己的 Claude Code / Cursor / Codex 对照裸写 Python vs Infal MCP，含 `score_showdown.py` 客观计分器）。
- **[`mcp/`](mcp/README.md)** — 27 工具内置 MCP Server 的 Official MCP Registry 清单（`server.json`）与 Claude Code / Cursor / Codex 接入指南。
- **[`benchmarks/v057_comparative/`](benchmarks/v057_comparative/REPORT.zh-CN.md)** — **四大支柱综合对照评测套件**（12 场景 AI 安全与治理、4 负载 × 5 语言逐位性能、三模型 V2.1 盲测、**支柱四硬核 5 模块架构与 4 层深目录老项目演进**及原始 JSON）。
- **[`benchmarks/infalbench/`](benchmarks/infalbench/README.md)** — 公开可复现 **InfalBench v2.0** 评测套件（12 题、8 语言适配器、9 探针、3 性能负载及脱敏实测报告）。
- **[`examples/`](examples/README.md)** — **12 个** 可复现演示（`python scripts/run-demos.py --infal <path>`），以 **Demo 11（一号标杆：OPC 订单计费与设备安全门禁中枢）**、**Demo 12（二号标杆：50 Hz 机器人闭环物理仿真器）**、Demo 10（全句式自然语言 + 10 大官方套件）与 Demo 8（生产签名保险箱/影子流量拦截/零代码交付台）为主线，并含 Demo 9（可选存量 Python 3 迁移桥）与 [`scripts/soak_test.py`](scripts/soak_test.py) 浸泡泄漏检测脚本。
- **[`docs/TCB_AUDIT_REPORT.md`](docs/TCB_AUDIT_REPORT.md)** — 943 行最小可审计 TCB 准入核架构、12 条不变式、12 项自审计漏洞修复与 10,000 次对抗模糊测试结果。
- **[`docs/SOAK_24H_UBUNTU_REPORT.md`](docs/SOAK_24H_UBUNTU_REPORT.md)** — Ubuntu 24.04 连续 24 小时（`86,400.62 s`）双负载浸泡实测终榜报告（`4,711,516` 请求、`0` 错误、零泄漏、PG16+Redis7 100% 池化）。
- **[`infal-harness`](https://github.com/unfalltable/infal-harness)** — 独立维护的零依赖上层 Agent / 机器人治理底座（4 层有界 SQLite 记忆、任务≠技能蒸馏、`COMPOSE` 多步编排、闭环联锁管线与 `.infal` 自举治理核）。
- **[`docs/REQUIREMENT_INFERENCE.md`](docs/REQUIREMENT_INFERENCE.md)** — 中英双语自然语言需求推导、JIT 探测与 DB/HTTP 效应约束完整说明。
- **[`docs/tutorial/`](docs/tutorial/README.md)** — 渐进式 16 章教程（**21/21** 纯受控自然语言代码块自动验真）。
- **[`packages/`](packages/README.md)** — **10 大**可复用纯 `.infal` 官方标准套件（`web_kit`、`data_kit`、`agent_kit`、`auth_kit`、`ledger_kit`、`webhook_kit`、`schedule_kit`、`obs_kit`、`control_kit`、`robotics_bus_kit`），覆盖 Web API、数据与 SQL、AI 技能、HMAC/RBAC 鉴权、商业账务、Webhook 签名防重放与退避死信、Cron 与分布式租约调度、W3C 追踪/SLO/熔断可观测性、单关节设备控制以及 CAN 2.0B/多关节/三模冗余工业机器人安全。
- **[`sdks/`](sdks/)** — 零依赖 C / Python / Node 宿主嵌入 SDK（支持签名 PBC/Vault 加载、热重载与 Cranelift JIT）。
- **[`ROADMAP.md`](ROADMAP.md)** & **[`SECURITY.md`](SECURITY.md)** — 公开路线图与安全漏洞私密披露指南。

---

## 许可协议与使用边界

- **最小可审计 TCB 验证核（`verifier/`）、示例代码（`examples/`）、标准套件（`packages/`）、宿主 SDK（`sdks/`）、MCP 清单（`mcp/`）与基准套件（`benchmarks/`）**：全部采用 **MIT 开源协议**，可自由审计守门人源码、复现 10,000 次对抗测试及所有基准实验。
- **预编译二进制与官方文档**：Copyright © 2026 `unfalltable`，**保留所有权利（All Rights Reserved）**。免费授权个人与团队用于**学习、技术评估、研究、内部非商用原型与公平公开评测**；未经书面授权禁止二次分发二进制、反编译或封装为商业产品/托管服务。详情见 [LICENSE](LICENSE) 与 [TRADEMARKS.md](TRADEMARKS.md)。
- **你编写的程序代码**：你使用 Infal 构建的所有 `.infal` 程序与套件归你 100% 所有。
- **核心编译器、虚拟机与 Studio 源码**：公开预览阶段保留在独立私有仓库中维护。
