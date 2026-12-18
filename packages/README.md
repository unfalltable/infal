# Infal Official Composable Standard Kits (`packages/`)

> **设计原则（AI 生产安全舱 vs 传统重框架）**：面向 AI 写入的可验证安全舱不应复制依赖运行时反射、隐式依赖注入与多层装饰器黑盒的传统重型框架（如 Spring / Django）。`packages/` 提供**薄、透明、显式组合、可静态证明**的纯 `.infal` 标准套件，每个模块自带 `#测试`，AI 只需阅读少量代码即可完整掌握并直接通过 `#引入` 复用。

| 套件 | 入口 | 核心能力 |
|---|---|---|
| [`web_kit`](web_kit/mod.infal) | `#引入 "./packages/web_kit/mod.infal"` | REST 路径模板匹配（`:param`）、URL 查询参数解码、标准成功/错误 JSON 信封、必填字段校验、非破坏性请求头校验（可直接配合 `infal serve` 的 `请求前拦截`） |
| [`data_kit`](data_kit/mod.infal) | `#引入 "./packages/data_kit/mod.infal"` | 边界安全分页计算、RFC-4180 CSV 分组聚合与导出、参数化幂等 SQLite 迁移执行器 |
| [`agent_kit`](agent_kit/mod.infal) | `#引入 "./packages/agent_kit/mod.infal"` | AI 技能标准响应信封、无损标识/多行协议边界校验、确定性 `uuid.v5` 幂等任务键、执行预算预警遥测 |

## 验证全部官方套件

```bash
infal test packages/web_kit/mod.infal
infal test packages/data_kit/mod.infal
infal test packages/agent_kit/mod.infal
```
