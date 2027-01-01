# Infal Official Composable Standard Kits (`packages/`)

> **设计原则（AI-Native 编程语言 vs 传统重框架）**：面向大模型的编程语言不应复制依赖运行时反射、隐式依赖注入与多层装饰器黑盒的传统重型框架（如 Spring / Django）。`packages/` 提供**薄、透明、显式组合、可静态验真**的纯 `.infal` 受控自然语言标准套件，覆盖**应用层项目开发**与**设备/机器人安全控制**，每个模块自带 `测试` / `性质`，AI 只需阅读少量代码即可通过 `引入` 直接复用。
>
> **全部 10 套统一采用全句式自然语言写法（`v0.60.0`）**：全部 10 大官方套件已统一采用**零 `#` 前缀、零英文点号标准库 API**的全句式受控自然语言（首行声明 `套件：...`，100% 纯 Rust 确定性解析、零内置大模型；既有 `#` 语法仍 100% 向下兼容并可自由跨模块互导）。

| 分类 | 套件 | 入口 | 核心能力与安全加固 |
|---|---|---|---|
| **应用层 · Web** | [`web_kit`](web_kit/mod.infal) | `引入 "./packages/web_kit/mod.infal"` | REST 路径模板匹配（拒绝空 `:param`）、容错 URL 查询参数解码、标准成功/错误 JSON 信封、必填字段非空校验、RFC 9110 大小写不敏感请求头白名单校验（直接配合 `infal serve` 的 `请求前拦截`） |
| **应用层 · 数据** | [`data_kit`](data_kit/mod.infal) | `引入 "./packages/data_kit/mod.infal"` | 空集安全分页计算（`总数 == 0` 钳位第 1 页）、RFC-4180 CSV 空单元格容错分组聚合与导出、参数化事务幂等 SQLite `CREATE TABLE`/`CREATE INDEX` 初始化迁移执行器 |
| **应用层 · 鉴权** | [`auth_kit`](auth_kit/mod.infal) | `引入 "./packages/auth_kit/mod.infal"` | 纯函数 `计算HMAC签名` 会话令牌签发与 `恒定时间相等` 验签（强制 >=16 字符密钥、过期与空密钥拦截）、Webhook 重放时间窗校验（建议配合 `std.tx` 幂等认领防窗口内单次重放）、显式 RBAC 角色权限矩阵 |
| **应用层 · 账务** | [`ledger_kit`](ledger_kit/mod.infal) | `引入 "./packages/ledger_kit/mod.infal"` | 整数分无浮点格式化、万分比费率契约校验、**最大余数法（Hamilton Method）**按权重无尾差公平分摊（性质测试证明 64/64 总和严格守恒且含溢出上界）、复式借贷平衡校验、防重打款状态机 |
| **应用层 · Agent** | [`agent_kit`](agent_kit/mod.infal) | `引入 "./packages/agent_kit/mod.infal"` | 防 `..` 路径穿越安全标识校验、无损多行协议边界校验、长度前缀防分隔符碰撞 `uuid.v5` 确定性任务键、AI 技能标准响应信封、执行预算预警遥测 |
| **应用层 · Webhook** | [`webhook_kit`](webhook_kit/mod.infal) | `引入 "./packages/webhook_kit/mod.infal"` | Stripe 风格 `t=...,v1=...` Webhook 签名头构造与恒定时间防重放核验、长度前缀防分隔符碰撞投递幂等键、形式化上下界证明的指数退避+有界抖动算法、以及基于类型化 `字典<整数, 文本>` 的死信队列（DLQ）重试策略状态机 |
| **应用层 · 定时调度** | [`schedule_kit`](schedule_kit/mod.infal) | `引入 "./packages/schedule_kit/mod.infal"` | Fail-Closed 标准 5 段 Cron 解析器（支持 `*` / `*/n` / `a-b` / `a-b/n` / 逗号列表，基于 `字典<整数, 布尔>` 自动去重数值升序）、精确时间点命中判定、以及带单调栅栏代际号的防脑裂分布式任务租约 |
| **应用层 · 可观测与韧性** | [`obs_kit`](obs_kit/mod.infal) | `引入 "./packages/obs_kit/mod.infal"` | 严格 W3C `traceparent` v00 校验解析与确定性子 Span 派生、整数精确 SLO 错误预算燃尽率定级、Fail-Closed 三态熔断器状态机（`CLOSED`/`OPEN`/`HALF_OPEN`）及零明文结构化日志敏感字段脱敏 |
| **控制层 · 设备/机器人** | [`control_kit`](control_kit/mod.infal) | `引入 "./packages/control_kit/mod.infal"` | 物理量限幅、防冲击斜率限幅、抗饱和定点 PID（含语义配置版 `按配置步进PID`）、双向电流转速与高低温物理安全包络、定点无超调 `一阶低通滤波`、单调收敛 `安全急停衰减`、传感器 `校验心跳新鲜度`，以及 12 字节 `编码大端32位整数` + `计算CRC32校验` 二进制设备协议帧封包与防篡改解析 |
| **控制层 · 工业总线与多关节** | [`robotics_bus_kit`](robotics_bus_kit/mod.infal) | `引入 "./packages/robotics_bus_kit/mod.infal"` | CAN 2.0B 29 位扩展帧二进制封包与 IEEE CRC-32 防篡改解码、纯整数毫米三轴笛卡尔工作空间电子围栏、多关节角度限位与单周期角速度钳位守护、以及三模冗余（TMR）2-of-3 降级与发散急停仲裁 |
| **控制层 · 具身智能实时运行核** | [`embodied_kit`](embodied_kit/mod.infal) | `引入 "./packages/embodied_kit/mod.infal"` | 共享内存黑板（`bb.*`）+ `plan_epoch` 原子抢占、反应式行为树仲裁核（人手/险情 > 视觉心跳 TTL > 暂停 > 代次抢占 > 微步）、固定步长笛卡尔微步插值与目标移位追踪/重规划判据、全双工本地毫秒级语音打断分类、以及 4 轴/6 轴全关节扭矩一致性 Fail-Closed 校验 |

## 一键验证全部 10 套官方套件（`v0.60.0`）

```bash
infal test packages/web_kit/mod.infal --no-ai
infal test packages/data_kit/mod.infal --no-ai
infal test packages/auth_kit/mod.infal --no-ai
infal test packages/ledger_kit/mod.infal --no-ai
infal test packages/agent_kit/mod.infal --no-ai
infal test packages/webhook_kit/mod.infal --no-ai
infal test packages/schedule_kit/mod.infal --no-ai
infal test packages/obs_kit/mod.infal --no-ai
infal test packages/control_kit/mod.infal --no-ai
infal test packages/robotics_bus_kit/mod.infal --no-ai
infal test packages/embodied_kit/mod.infal --no-ai
```
