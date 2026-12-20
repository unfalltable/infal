# Infal Official Composable Standard Kits (`packages/`)

> **设计原则（AI-Native 编程语言 vs 传统重框架）**：面向大模型的编程语言不应复制依赖运行时反射、隐式依赖注入与多层装饰器黑盒的传统重型框架（如 Spring / Django）。`packages/` 提供**薄、透明、显式组合、可静态验真**的纯 `.infal` 受控自然语言标准套件，覆盖**应用层项目开发**与**设备/机器人安全控制**，每个模块自带 `测试` / `性质`，AI 只需阅读少量代码即可通过 `引入` 直接复用。
>
> **全句式自然语言写法（`main` / upcoming `v0.60.0`）**：`auth_kit`、`ledger_kit`、`control_kit` 已升级为**零 `#` 前缀、零英文点号标准库 API**的全句式受控自然语言（首行声明 `套件：...`，使用 `定义方法 ... 接收(...)`、`设 ... 为 ...`、`把 ... 增加/改为 ...`、`向 ... 追加 ...`、`计算HMAC签名`、`恒定时间相等`、`编码大端32位整数`、`计算CRC32校验` 等 100% 确定性纯 Rust 解析语法；既有 `#` 语法的 `web_kit`/`data_kit`/`agent_kit` 100% 兼容并可自由跨模块互导）。

| 分类 | 套件 | 语法风格 | 入口 | 核心能力 |
|---|---|---|---|---|
| **应用层 · Web** | [`web_kit`](web_kit/mod.infal) | `#` 兼容风格（`v0.59.0+`） | `引入 "./packages/web_kit/mod.infal"` | REST 路径模板匹配（`:param`）、URL 查询参数解码、标准成功/错误 JSON 信封、必填字段校验、非破坏性请求头校验（可直接配合 `infal serve` 的 `请求前拦截`） |
| **应用层 · 数据** | [`data_kit`](data_kit/mod.infal) | `#` 兼容风格（`v0.59.0+`） | `引入 "./packages/data_kit/mod.infal"` | 边界安全分页计算、RFC-4180 CSV 分组聚合与导出、参数化幂等 SQLite 迁移执行器 |
| **应用层 · 鉴权** | [`auth_kit`](auth_kit/mod.infal) | **全句式 CNL**（`main` / `v0.60.0+`） | `引入 "./packages/auth_kit/mod.infal"` | `计算HMAC签名` 会话令牌签发与 `恒定时间相等` 验签（含过期拦截）、Webhook 重放时间窗校验、显式 RBAC 角色权限矩阵 |
| **应用层 · 账务** | [`ledger_kit`](ledger_kit/mod.infal) | **全句式 CNL**（`main` / `v0.60.0+`） | `引入 "./packages/ledger_kit/mod.infal"` | 整数分无浮点格式化、万分比费率契约校验、按权重无尾差分摊（性质测试证明永不丢分）、复式借贷平衡校验、防重打款状态机 |
| **应用层 · Agent** | [`agent_kit`](agent_kit/mod.infal) | `#` 兼容风格（`v0.59.0+`） | `引入 "./packages/agent_kit/mod.infal"` | AI 技能标准响应信封、无损标识/多行协议边界校验、确定性 `uuid.v5` 幂等任务键、执行预算预警遥测 |
| **控制层 · 设备/机器人** | [`control_kit`](control_kit/mod.infal) | **全句式 CNL**（`main` / `v0.60.0+`） | `引入 "./packages/control_kit/mod.infal"` | 物理量限幅、防冲击斜率限幅、抗饱和定点 PID 控制器、温流转物理安全包络检查、12 字节 `编码大端32位整数` + `计算CRC32校验` 二进制设备协议帧封包与防篡改解析 |

## 一键验证全部 6 套官方套件（`main` / `v0.60.0+`）

```bash
infal test packages/web_kit/mod.infal --no-ai
infal test packages/data_kit/mod.infal --no-ai
infal test packages/auth_kit/mod.infal --no-ai
infal test packages/ledger_kit/mod.infal --no-ai
infal test packages/agent_kit/mod.infal --no-ai
infal test packages/control_kit/mod.infal --no-ai
```
