[← 上一章：脚手架与官方组合套件](14-scaffolding-and-kits.md) | [返回目录](README.md) | [下一章：JIT 性能剖析、回放与单文件打包 →](16-jit-profiling-and-pack.md)

# 第 15 章：AI 自主编程工作流与防退化闭环

## 本节学什么
- **低 Token 按需自省**：让 AI 无需背诵全部文档，用 `primer --core`、`describe`、`spec --nl --json`、`suggest` 按需查询。
- **双语法原生防跑偏宪章与未完成占位**：在受控自然语言中直接写 `#需求` / `#禁止` / `#决策` 与 `#待实现`（在正交语法中用 `req` / `forbid` / `decision` 与 `todo("...")`），让编译器实时计算客观完成度（`infal progress`）并阻断未实现代码上线。
- **人类 1 分钟交付审阅卡（`infal review`）**、**语义节点级安全修改（`verify-patch` + `--diff-last`）**、**真实录屏转离线模拟夹具（`trace-to-mock`）** 与 **27 工具 MCP / LSP 接入**。

---

## 用中文实现一个能从反馈中学习的 Agent

公开演示 [协同消歧与自主巡检机器人示例](../../examples/07-v21-collaborative-clarification/README.md) 展示了协作态（`SUPERVISED`）与自主态（`AUTONOMOUS`）双模式闭环；核心仓另附多模块状态学习巡检示例（`pons-core/examples/learning-patrol`）。

编写外部能力时，给 `check`、`test`、`progress`、`review` 和 `run` 传入相同的 `--plugin` 清单。验证会启动清单指定的进程来发现工具，测试中应提供 `#模拟能力` 和 `#严格模拟 真`。多个参数使用单个具名映射，避免远端返回的字段顺序改变调用语义。工具超时后先核对实际结果，不要自动重试有副作用的动作。

运行 `verify-patch` 时从项目根目录启动，先查看验证范围和受影响入口，再考虑写入。MCP 的 `baselinePath` 与 `baselineSource` 二选一，可与候选文件或候选源码交叉使用。多文件基线请提供路径。若遇到 `NO_VALID_INPUTS`，表示没有自动生成满足前置条件的输入，需用显式样例检查，再决定是否可以采用变更。

## 1. 带 `#req` / `#forbid` / `#decision` 宪章的完整示例（英文受控自然语言）

```infal
#decision D-001 "Store all money internally as integer cents to avoid float drift", locked
#forbid F-001 "Core pricing function must never access network", caps("net.*", "http.*")
#req R-001 "Discount must stay within 0..50%", locked, verified_by(fn::apply_discount, test::discount_bounds)

#fn apply_discount, pub, pure, params(price_cents: i64, pct: i64), returns i64
  #requires price_cents >= 0 && pct >= 0 && pct <= 50, message "valid price and discount range"
  #ensures result >= 0 && result <= price_cents, message "discounted price stays in [0, price]"
  #return price_cents - idiv(price_cents * pct, 100)

#test discount_bounds
  #assert apply_discount(1000, 0) == 1000, message "0% discount"
  #assert apply_discount(1000, 20) == 800, message "20% discount"
  #assert apply_discount(1000, 50) == 500, message "50% max discount"

#print "discounted=" + to_string(apply_discount(1000, 20))
```

---

## 2. 面向 AI / Agent 的标准自主开发流水线

```bash
# 1. 按需获取语言知识（极低 Token 消耗）
infal primer --core
infal spec --nl --json
infal describe set.intersect --json

# 2. 锁定原始需求与冻结验收基线（可选 --key Ed25519 密码学签名）
infal charter lock pricing.infal --key approver.key

# 3. 修改前：提取单函数最小上下文 + 全项目影响分析
infal context pricing.infal --function apply_discount --json
infal impact pricing.infal --function apply_discount --json

# 4. 隔离试改：自动发现上游入口、重跑冻结验收、阻止删测试/扩权限/证明退化，全部通过才原子落盘
infal verify-patch pricing.infal --patch fix.json --lock infal.charter.lock.json --pubkey approver.pub --apply --json

# 5. 失败时开启紧凑修复诊断 + 跨尝试差分/停滞告警（自动识别"修 A 坏 B"与死循环）
infal test pricing.infal --diff-last --json --compact-diagnostics

# 6. 编译器客观进度账本 & 人类 1 分钟交付风险审阅卡
infal progress pricing.infal --lock infal.charter.lock.json --md
infal review pricing.infal --baseline pricing.old.infal --lock infal.charter.lock.json --md

# 7. 将真实录屏转换为离线模拟测试夹具（避免手写 Mock 失真）
infal run app.infal --record trace.json
infal trace-to-mock trace.json -o tests_from_trace.infal

# 8. 跨会话 / 跨模型零历史交接简报
infal charter brief pricing.infal
```

---

## 3. 受控自然语言的原生宪章（`#需求` / `#禁止` / `#决策`）与 `#待实现` 占位示例

```infal
#决策 D-001 "金额统一采用整数分存储"，锁定
#禁止 F-001 "定价核心严禁执行外部进程"，禁止能力（"proc.exec"）
#需求 R-001 "折扣不可为负且不超过50%"，锁定，验证绑定（函数::计算折后价，测试::校验折扣边界）

#方法 计算折后价，公开，纯函数，参数（原价分: 整数，折扣: 整数），返回 整数
  #前置：原价分 大于等于 0 且 折扣 大于等于 0 且 折扣 小于等于 50，说明 "合法原价与折扣范围"
  #后置：返回值 大于等于 0 且 返回值 小于等于 原价分，说明 "折后价不越界"
  #返回 原价分 - 整除(原价分 * 折扣, 100)

#测试 校验折扣边界
  #断言 计算折后价(1000, 0) 等于 1000，说明 "0折"
  #断言 计算折后价(1000, 20) 等于 800，说明 "8折"
  #断言 计算折后价(1000, 50) 等于 500，说明 "5折封顶"

#打印 "discounted=" + 转文本(计算折后价(1000, 20))
```

> 提示：尚未实现的函数体请写 `#待实现 "待接入阶梯规则"`（或 `todo("...")`），切勿写 `#返回 0` 蒙混过关——`infal progress` 会将其列为明确阻塞项，且 `infal pack` / `infal serve` 会自动拦截交付。

---

## 4. MCP 与 IDE LSP 一键接入

- **MCP Server**：运行 `infal mcp` 即可把 17 个零 Node 工具（含 `infal_progress`、`infal_review`、`infal_suggest`、`infal_verify_source`、`infal_run_specs`、`infal_context`、`infal_mutate_test` 等）直接暴露给 Claude / Codex / Antigravity 等大模型客户端。
- **LSP 语言服务器**：运行 `infal lsp` 提供实时诊断、跳转与补全。

## 课后练习
1. 把上面示例保存为 `pricing.infal`，先执行 `infal charter lock pricing.infal`，再试着修改 `R_001` 的文字描述或把 `apply_discount` 改成错误逻辑，观察 `infal charter check pricing.infal --lock infal.charter.lock.json` 如何精确拦截退化。

[← 上一章：脚手架与官方组合套件](14-scaffolding-and-kits.md) | [返回目录](README.md) | [下一章：JIT 性能剖析、回放与单文件打包 →](16-jit-profiling-and-pack.md)
