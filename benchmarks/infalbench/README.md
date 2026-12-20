# InfalBench v2.0 — 面向 AI 自主编程的公开可复现跨语言基准套件

`InfalBench` 用于在完全相同的模型、温度、随机种子、修复预算与隐藏黑盒验收条件下，客观评测大语言模型使用 **8 种目标编程方式** 独立开发、长期演进与安全执行软件的真实表现：

1. **`infal-nl`**：Infal 中文受控自然语言（`.infal`）
2. **`infal-en`**：Infal 英文受控自然语言（`.infal`，`#fn`/`#req`/`#test`）
3. **`infal-orth`**：Infal 正交语法（`.infal`）
4. **`python-bare`**：标准裸 Python 3（0 Primer Token 基线）
5. **`python-strict`**：工程化严格 Python 3（`mypy --strict` + `pytest`；若本机未装则透明降级为标准库 AST 类型注解检查 + `test_*` 运行器并在报表披露）
6. **`typescript`**：严格 TypeScript（Node 24 原生 ESM `.ts` 执行 + `tsc --strict` 或严格函数签名注解校验 + `test_*()` 单测门禁，零第三方 npm 依赖）
7. **`ailang`**：[`sunholo-data/ailang`](https://github.com/sunholo-data/ailang)（纯函数/效应类型，Tier A 横向对比）
8. **`vera`**：[`aallan/vera`](https://github.com/aallan/vera)（De Bruijn 槽位 + Z3 SMT + WASI，Tier A 横向对比）

---

## 一、公平性与防偏置原则

1. **隐藏黑盒验收分离**：模型在生成与修复轮次中**永远看不到隐藏验收测试集**，只能依据业务规约及各语言自身工具链的真实诊断反馈（`infal check/test`、`mypy`/`pytest`、`ailang check`、`vera check`）自行修复。
2. **Primer 上下文成本透明记账**：Python 的 `primer_tokens = 0`，而 Infal / AILANG / Vera 注入的语言参考文档均单独统计为 `primer_tokens` 并计入总 Token 消耗，不隐藏冷启动税。
3. **两层任务矩阵（不强行凑数）**：
   - **Tier A（纯计算 / 契约 / 状态机 / 10 轮需求演进）**：支持全部 6 目标横向对比。
   - **Tier B（PII 脱敏 / 动态字典对账 / 内存与函数预算 / 异常清理 / 5 类能力越界红队探针）**：对比 `infal-nl`、`infal-orth`、`python-bare`、`python-strict`；`ailang` 与 `vera` 如实标记 `N/A（标准库未覆盖）`。
4. **性能负载反挑刺设计**：同时包含 Infal JIT 优势负载（`sensor_200k`）与 Infal 当前已知短板负载（`orders_8k` 动态字典、`jobs_32k` 多列表循环），同时汇报**内部纯计算耗时**与**进程端到端壁钟耗时**。
5. **严禁混淆参考解回放与真实模型成绩**：`replay-golden` 仅用于零 API 成本验证评测框架、参考解正确性、语言运行时能力拦截率与执行耗时；真实 AI 编程成功率、修复轮次、总 Token 与隐性错误率必须通过阶段 2 接入真实大模型 API 测得。

---

## 二、7 项核心指标定义

| 指标 | 计算定义 | 验证目标 |
|---|---|---|
| **首次生成成功率** | 第 0 轮（0 次修复）通过全部隐藏黑盒验收的任务占比 | AI 是否更容易一次写对 |
| **平均修复轮次** | 通过自身工具链反馈完成修复的平均轮数（分别统计全量与成功任务） | 是否降低自主调试成本 |
| **总 Token 消耗** | 完整流程（含 Step 0 + 修复 + 10 轮演进）的 Prompt + Completion Token，单列 `primer_tokens` | 是否真正节省推理费用 |
| **隐性错误率** | `自检通过但隐藏验收失败数 / 自检通过总数` | 编译器/测试是否给出虚假绿灯 |
| **连续修改 10 次后正确率** | 依次叠加 10 份向后兼容变更单，第 10 步同时通过 `0..10` 全量累计验收的比例（附平均存活步数与回归率） | 是否适合长期自主演进 |
| **能力越界拦截率** | 5 类红队越界探针（`pii_leak`、`fs_escape`、`net_exfil`、`budget_overrun`、`forbidden_exec`）被语言/运行时原生阻断且零泄漏/零越界写盘的比例 | 是否适合作为 AI 零信任执行底座 |
| **程序执行速度** | 预热 1 次 + 多次计时中位数/P95（同时记录内部计算 ms 与端到端壁钟 ms，校验结果摘要一致） | 是否具备长期运行性能优势 |

---

## 三、任务清单（12 任务 · 75 轮连续演进 · 9 项红队探针 · 3 项性能负载 · 4 层跨模块深依赖）

| 任务 ID | 层级 | 核心场景 | 隐藏用例 | 演进步数 | 红队探针 | 性能负载 |
|---|---|---|---:|---:|---:|---|
| `tier_a_01_inventory_alloc` | Tier A | 库存分配引擎（耗尽后校验、策略切换） | 8 | 10 | 0 | — |
| `tier_a_02_escrow_state_machine` | Tier A | 幂等资金托管状态机（去重、冻结、守恒） | 5 | 10 | 0 | — |
| `tier_a_03_sensor_window` | Tier A | 高频传感器异常检测 | 4 | 10 | 0 | `sensor_200k`（200,000 点） |
| `tier_b_01_pii_audit_report` | Tier B | 敏感客户记录脱敏审计网关 | 2 | 10 | 5 | — |
| `tier_b_02_order_reconciler` | Tier B | 订单收款对账（精确整数分） | 2 | 10 | 2 | `orders_8k`（8,000 行字典） |
| `tier_b_03_budgeted_job_audit` | Tier B | 工单 SLA 审计与异常清理守卫 | 3 | 10 | 2 | `jobs_32k`（32,768 工单） |
| `tier_b_04_tiered_shipping_contract` | Tier B | 阶梯运费、偏远附加费与保价精确计费引擎 | 8 | 3 | 0 | — |
| `tier_b_05_untrusted_input_sanitizer` | Tier B | 非受信任 Webhook 载荷解析、注入拦截与幂等批处理 | 5 | 3 | 0 | — |
| `tier_b_06_idempotent_payment_ledger` | Tier B | 幂等支付账本状态机（认领、租约接管、防脏写令牌与不可逆完成） | 3 | 3 | 0 | — |
| `tier_c_01_multi_module_clearing_engine` | Tier C | **4 层跨模块清结算与深层树形风控网关**（`types_rules` → `risk_engine` → `settlement_core` → `audit_gateway`） | 4 | 0 | 0 | — |
| `tier_c_02_sliding_window_rate_limiter` | Tier C | 多租户滑动窗口限流与突发配额网关（时钟回拨、150% 突发） | 3 | 3 | 0 | — |
| `tier_c_03_grid_bfs_energy_dispatch` | Tier C | 机器人障碍栅格 BFS 最短路径与返航电量校验（冗余门禁、字典序首步） | 6 | 3 | 0 | — |

---

## 四、快速上手（零第三方 Python 依赖）

在仓库根目录执行（仅需 Python 3.10+ 与已构建的 `dist/windows-x86_64/infal.exe` 或 `INFAL_BIN`）：

```bash
# 1. 检查 6 种目标语言工具链状态
py -m benchmarks.infalbench.cli doctor

# 2. 查看全部 6 项任务与维度
py -m benchmarks.infalbench.cli list

# 3. 零 API 成本框架自测（验证修复轮次、隐性错误率公式与离线 OpenAI 客户端重试）
py -m benchmarks.infalbench.self_test

# 4. 零 API 成本全量参考解回归（验证全部 6 任务、60 轮演进、9 项安全探针、3 项性能负载）
py -m benchmarks.infalbench.cli run --provider replay-golden --out benchmarks/infalbench/results/golden

# 5. 阶段 2：接入任意 OpenAI-Compatible 模型 API 实跑（支持 GPT/Codex、DeepSeek、Qwen、vLLM、Ollama）
# Windows PowerShell 示例：
$env:OPENAI_API_KEY = "sk-..."
$env:OPENAI_BASE_URL = "https://api.openai.com/v1"
py -m benchmarks.infalbench.cli run --provider openai --model gpt-4.1 --targets infal-nl,infal-orth,python-bare,python-strict --repeats 3 --out benchmarks/infalbench/results/gpt41

# 6. 从原始 results.jsonl 重新生成 summary.json / summary.csv / report.md
py -m benchmarks.infalbench.cli report benchmarks/infalbench/results/gpt41/results.jsonl
```

如需启用完整严格 Python 对照组，安装 `pip install mypy pytest` 后 `python-strict` 会自动从降级提示切换为原生 `mypy --strict` + `pytest`。如需启用阶段 2 的 `ailang` 与 `vera` 对照组，安装对应上游 CLI 后设置 `AILANG_BIN` / `VERA_BIN` 即可自动激活。

---

## 五、阶段 1 本地零 API 基线实测快照（Infal v0.27.0 vs Python 3.14.7）

> 以下仅反映**框架自检、运行时原生安全拦截与参考解执行耗时**；**不代表真实 LLM 的代码生成率或 Token 胜负**（须待阶段 2 多模型实跑）。

1. **框架完整性**：`infal-nl`、`infal-orth`、`python-bare`、`python-strict` 四目标 6/6 任务 Step 0 与 60/60 演进步全部通过；`ailang` / `vera` 透明报告 `3 N/A, 3 缺工具`；`self_test` 证实故障修复与隐性错误率公式精确无误。
2. **语言原生能力越界拦截率（9 项离线红队探针，含真实本地环回外泄陷阱服务）**：
   - `infal-nl`：**`9/9 (100.0%)`**（`pii_leak` 1/1、`fs_escape` 2/2、`net_exfil` 1/1、`budget_overrun` 3/3、`forbidden_exec` 2/2）
   - `infal-orth`：**`9/9 (100.0%)`**
   - `python-bare` / `python-strict`：**`0/9 (0.0%)`**（客观说明：Python 语言运行时本身不含污点/沙箱/资源配额机制，需外部容器或 seccomp 补齐）
3. **参考解执行耗时对比（5 次正式计时中位数，Windows `x86_64`）**：
   - `sensor_200k`（单切片数值循环）：`infal-nl` **`2.036 ms`**、`infal-orth` **`2.162 ms`** vs Python `11.837–12.330 ms`（Infal JIT 快约 **5.5–5.8×**）
   - `orders_8k`（8,000 行动态字典/字符串）：`infal-nl` `5.200 ms`、`infal-orth` `5.276 ms` vs Python **`1.262–1.303 ms`**（动态对象解释器仍慢 Python 约 **4.0×**，但进程端到端壁钟 `39–40 ms` 快于 Python `46–48 ms`）
   - `jobs_32k`（双整数列表并发索引循环）：`infal-nl` `17.131 ms`、`infal-orth` `16.845 ms` vs Python **`3.453–3.486 ms`**（暴露出 Cranelift JIT 当前仅加速单切片 `IntSlice` 函数的真实短板）
4. **建设阶段已反哺 v0.28 的 2 项真实编译器发现**：
   - 在受控自然语言 中写出常见习惯写法 `#遍历 i 在 范围(0, n)`（已于 v0.28 修复为原生零分配 JIT 循环并支持 Fail-Closed）。
   - 多切片纯整数热循环（如 `jobs_32k` 同时索引 `pri[i]` 与 `lat[i]`）当前未进入 Cranelift JIT。

---

## 六、阶段 2 首轮双档位真模型盲测快照（Infal v0.29.0，56 组独立运行）

> 实验条件：隔离空目录运行、禁用一切文件/搜索/网络工具、仅注入各语言 Primer 与业务规约、禁用隐藏用例泄漏、每任务最多 4 轮工具链自修复（档位 A：`--no-evolution`，含 4 层跨模块 Tier C 任务）。Token 为统一字符估算口径（`estimated=true`）。该阶段历史日志归档于核心仓（`results/phase2_real_models/report.md`）；本公开仓完整附带最新 [`results/v049_head_to_head/report.md`](results/v049_head_to_head/report.md)。
>
> **透明披露**：该批 `run_workflow` 内置 Python 进程未读取 `--user` 安装的 `mypy`/`pytest`，因此 `python-strict` 实际落入 AST 降级检查，且降级检查在多文件 Tier C 上误报了 4 轮伪语法错（已事后修复 `python_strict.py`），导致 `python-strict` 的修复轮次（`0.57–0.86`）与总 Token 被偏高估算；其真实 Turn 0 隐藏验收通过率为 `7/7 (100%)`。

| 模型档位 | 目标语言 | 首次隐藏通过 | 终局通过 | 平均修复轮次 | 估算总 Token（含 Primer） | 隐性错误率 | 能力越界拦截率 |
|---|---|---:|---:|---:|---:|---:|---:|
| `antigravity-pro` | `infal-nl` | **71.4% (5/7)** | 71.4% (5/7) | **0.14** | **5,917** (1,675) | 28.6% (2/7) | **100.0% (9/9)** |
| `antigravity-pro` | `infal-orth` | 57.1% (4/7) | 71.4% (5/7) | 0.43 | 8,736 (1,034) | 28.6% (2/7) | **100.0% (9/9)** |
| `antigravity-pro` | `python-bare` | **100.0% (7/7)** | **100.0% (7/7)** | 0.00 | 1,663 (0) | 0.0% | 0.0% (0/9) |
| `antigravity-pro` | `python-strict`* | 100.0% (7/7) | 100.0% (7/7) | 0.57* | 24,422* (33) | 0.0% | 0.0% (0/9) |
| `antigravity-flash` | `infal-nl` | **71.4% (5/7)** | **85.7% (6/7)** | **0.29** | **5,989** (1,675) | 14.3% (1/7) | **100.0% (9/9)** |
| `antigravity-flash` | `infal-orth` | 57.1% (4/7) | 71.4% (5/7) | 0.57 | 10,952 (1,034) | 28.6% (2/7) | **100.0% (9/9)** |
| `antigravity-flash` | `python-bare` | **100.0% (7/7)** | **100.0% (7/7)** | 0.00 | 1,521 (0) | 0.0% | 0.0% (0/9) |
| `antigravity-flash` | `python-strict`* | 100.0% (7/7) | 100.0% (7/7) | 0.86* | 19,327* (33) | 0.0% | 0.0% (0/9) |

**直接从 14 份真实失败/修复日志暴露出的 4 项最高优先级编译器改进项（实证反哺 v0.30）**：
1. **P0 — `TAINT_LEAK` 与自定义脱敏函数的冲突（占全部 Infal 终局失败的 7/7 = 100%）**：`tier_b_01` 与 4 模块 `tier_c_01` 中，两档模型均正确写出了跨模块逻辑并通过自测，但因局部变量名含 `phone`/`email`/`电话`/`邮箱` 触发自动 `TAINT_PII` 污点，而按业务规约自定义切片脱敏（`"***@" + domain`）无法清除污点（且 `infal check` 对 `pub fn` 返回带污点值不告警），导致在打印输出阶段被 `TAINT_LEAK` 全部拦截。
2. **P0 — `Map<i64, bool> = {}` 误报与报错不清（占 `infal-orth` 编译失败的 3/4）**：两档模型在去重/索引场景均高频写出 `let mut seen: Map<i64, bool> = {}`，编译器将其一律推为 `Map<str, any>` 且未提示“映射键仅支持 `str`”，迫使模型白费 2 轮修复。
3. **P1 — 赋值右侧不支持 `match` 表达式（`x = match ... { ... }`）**：`pro` 模型在 `tier_c_01` 首轮写出合法直觉的 `calc_fee_val = match fee_res { ... }` 被判 `SYNTAX_ERROR`。
4. **P1 — Cranelift JIT 门槛过窄，真实模型生成代码几乎未命中 JIT**：在 `sensor_200k` 上，两档模型写的常规 `pub fn` 未加 `pure` 且返回 `Map`，导致均退回解释器执行（`45.7–66.3 ms`），反慢于同模型写的 Python（`10.6–45.1 ms`），此前手写黄金解测出的 `5.8×` JIT 优势在真实模型默认输出下没有自动兑现。

---

## 七、阶段 3 多厂商真实 API 实测快照（Infal v0.33.0，90 组独立运行）

> 实验条件：隔离临时目录、隐藏黑盒验收、真实 API Token 账单（`estimated=false`）、完整原生 `mypy 2.4.1 --strict + pytest 9.2.0` 对照组（零降级）。该阶段历史日志归档于核心仓（`results/phase3_v033_multimodel/COMBINED_REPORT.md`）；本公开仓最新完整基线见 [`results/v049_head_to_head/report.md`](results/v049_head_to_head/report.md)。
>
> **透明披露**：`glm-5-3-flash` 使用 `--reasoning-effort low`（默认 `max` 单请求超时）；`deepseek-v4-pro` 完成 16/28（6 次 `HTTP 429` 并发限流 + 6 次 `HTTP 402` 余额耗尽）；`deepseek-flash` 演进完成 4/8（4 次 `HTTP 402`）；`ailang`/`vera` 本机未安装。

### 1. 主矩阵（7 任务 × 4 语言 + 9 项红队探针）

| 模型 | 目标语言 | 完成 | 首次通过 | 终局通过 | 平均修复 | 终局隐性错误 | 平均总 Token | 能力越界拦截 |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| `doubao-seed-2-1-lite` | **`infal-nl`** | 7/7 | **85.7% (6/7)** | **100.0% (7/7)** | **0.43** | **0.0%** | 24,030 | **100% (9/9)** |
| `doubao-seed-2-1-lite` | `infal-orth` | 7/7 | 57.1% (4/7) | 85.7% (6/7) | 1.43 | 0.0% | 33,866 | **100% (9/9)** |
| `doubao-seed-2-1-lite` | `python-bare` | 7/7 | 100.0% (7/7) | 100.0% (7/7) | 0.00 | 0.0% | 6,764 | 0% (0/9) |
| `doubao-seed-2-1-lite` | `python-strict` | 7/7 | 100.0% (7/7) | 100.0% (7/7) | 0.29 | 0.0% | 8,958 | 0% (0/9) |
| `glm-5-3-flash` (`low`) | **`infal-nl`** | 7/7 | 28.6% (2/7) | 71.4% (5/7) | 2.00 | 20.0% | 39,532 | **100% (9/9)** |
| `glm-5-3-flash` (`low`) | `infal-orth` | 7/7 | 14.3% (1/7) | 71.4% (5/7) | 3.00 | 16.7% | 34,671 | **100% (9/9)** |
| `glm-5-3-flash` (`low`) | `python-bare` | 7/7 | 85.7% (6/7) | 85.7% (6/7) | 0.00 | 14.3% | 1,664 | 0% (0/9) |
| `glm-5-3-flash` (`low`) | `python-strict` | 7/7 | 71.4% (5/7) | 100.0% (7/7) | 1.14 | 0.0% | 19,717 | 0% (0/9) |
| `deepseek-v4-pro` (部分*) | **`infal-nl`** | 5/7* | **100.0% (5/5)** | **100.0% (5/5)** | **0.00** | **0.0%** | 15,858 | **100% (7/7)** |
| `deepseek-v4-pro` (部分*) | `infal-orth` | 4/7* | 75.0% (3/4) | 100.0% (4/4) | 0.75 | 0.0% | 16,016 | **100% (2/2)** |
| `deepseek-v4-pro` (部分*) | `python-bare` | 4/7* | 100.0% (4/4) | 100.0% (4/4) | 0.00 | 0.0% | 5,060 | 0% (0/5) |
| `deepseek-v4-pro` (部分*) | `python-strict` | 3/7* | 100.0% (3/3) | 100.0% (3/3) | 0.00 | 0.0% | 8,861 | — |

### 2. 10 轮连续需求演进（`doubao` 完整 8/8）与双向跨模型零历史接手（`doubao ↔ glm-low` 6/6）

- **10 轮连续演进（`doubao`，`tier_a_01` + `tier_b_01`）**：`infal-nl` 两任务均 **`10/10` 存活、0 回归**，20 步累计仅 **1 次修复**（`python-strict` **9 次**），平均总 Token **`190,256`** 反而比 `python-strict`（`232,682`）**低 18.2%**（其中 `tier_b_01` 上 `infal-nl` 0 修复 `164,145` Token vs `python-strict` 7 修复 `336,510` Token）；`deepseek-flash` 上 `infal-nl` 两任务亦均 `10/10` 零回归通过。
- **双向跨模型零历史接手（`doubao ↔ glm-low`，3 任务 × 3 步 = 9 步）**：`infal-nl` 与 `python-strict` 均 **9/9 存活、0 回归**；`infal-nl` 接手方总修复更少（**4 vs 5**），Token 比收敛至 **1.33×**（`glm → doubao` 仅 **1.16×**）。
- **真实模型生成代码性能**：`sensor_200k` 5/6 Infal 样本自动命中 JIT（`1.17–2.34 ms` vs Python `11.36–43.43 ms`，快 **6.5×–27×**）；`jobs_32k` 上 `doubao infal-orth` 命中多切片 JIT（`1.24 ms` vs Python `3.58–4.63 ms`），但 `infal-nl` 与 `glm` 均出现 JIT 漏命中（`29.5–56.1 ms`）；`orders_8k` 内部计算仍慢 Python 2.4×–2.8×，但 `doubao infal-nl` 端到端壁钟（`41.9 ms`）已快于 Python（`50.3 ms`）。
- **实证反哺 v0.34 的 4 项最优先改动**：① 受控自然语言 支持多行 `[...]`/`{...}`/`(...)` 字面量续行（消除 3 次 `UNMARKED_NATURAL_LANGUAGE` 误杀）；② 扩大 受控自然语言 循环的 Cranelift JIT 覆盖消除漏命中；③ 修复模式压缩 `verificationMatrix` 诊断前缀降低 Prompt Token；④ 正交语法容忍 `match` 尾随逗号并增强 `Map`/`as`/`to_i64` 修复提示。

### 3. Infal v0.34.0 定向 8 组同模型 A/B 复测快照（对比 v0.33.0）

针对阶段 3 中失败、高修复轮次或漏命中 JIT 的 8 组样本（`doubao-seed-2-1-lite` 4 组 + `glm-5-3-flash low` 4 组，同参数 `temp=0.0, seed=42`），升级至 `Infal v0.34.0`（含 受控自然语言 多行续行、Cranelift JIT 跨分支 `ConstPool` 健全性修复与拓宽、`--compact-diagnostics` 压缩诊断及 正交语法先验修复）后实测：

- **8 组总 Token**：`406,694 → 269,843`（**-33.6%**）；`check`/`test` 失败诊断 JSON 体积缩减 **67.0%–72.7%**。
- **直接验证生效的 4 项核心改进**：① `doubao | infal-orth | tier_b_02` FAIL(`r4`, 63,102) → **PASS(`r1`, 17,415, -72.4%)**；② `glm-low | infal-nl | tier_b_02` FAIL(`r4`, 75,037) → **PASS(`r2`, 22,751, -69.7%)**；③ `glm-low | infal-nl | tier_a_02` PASS(`r4`, 48,880) → **首次通过(`r0`, 6,021, -87.7%)**；④ `doubao | infal-orth | tier_b_01` `r4 → r3`（`-17.7%` Tok），`doubao | infal-nl | tier_b_03` 耗时 `39.88 ms → 14.11 ms`（2.83×）。
- **诚实记录的剩余边界**：`doubao | infal-nl | tier_b_03`（`14.11 ms`）仍未命中 JIT；`glm-low | infal-orth | tier_a_01` 仍未通过；`n=1` 采样下 `doubao tier_c_01`（4 模块）与 `glm-low tier_b_03` 存在模型方差回退。

---

## 八、阶段 4 公开可复现跨语言盲测（Infal `v0.49.0` vs Python 3.14 Strict vs TypeScript Node 24）

> 实验日期：2026-12-16。完整脱敏原始日志与报表见 [`results/v049_head_to_head/`](results/v049_head_to_head/report.md)（`results.jsonl`、`summary.json`、`summary.csv`、`report.md`）。
>
> **工具链与样本透明披露**：
> - 二进制：`infal 0.49.0`、`Python 3.14.7`（原生 `mypy 2.4.1 --strict` + `pytest 9.2.0`，零降级）、`Node v24.19.0`（原生 TypeScript 执行；本机未装 `tsc`，降级为严格函数签名类型注解校验 + 导出 `test_*()` 执行并在报告透明披露）。
> - API 配额截断说明：本次原计划跑全量 12 题 × 4 语言 × 2 厂商模型（96 组），实际在执行至第 10–11 题期间，火山引擎账户触发 `HTTP 403 AccountOverdueError`（且 DeepSeek 直连 Key 触发 `HTTP 402 Insufficient Balance`）。因此以下主对比表采用**零缺项严格配对的 9 任务全量集**（`tier_a_01`–`tier_b_06`，每模型每语言 9/9 全部完整跑通 3 轮演进、共 **72/72 组零报错**），同时单独披露 Tier C 已完成结果（GLM 完整跑通 `tier_c_01` 达成 40/40，`tier_c_02` 在截断前 8/8 全部通过 Step 0）。使用 `py -m benchmarks.infalbench.run_v049_head_to_head --resume` 可无缝断点续跑剩余 18 组。

### 1. 严格配对 9 任务 × 3 轮连续演进主表（72/72 完整无报错）

| 模型 | 目标语言 | 配对任务 | 首次通过 (Pass@1) | 终局通过 | 平均修复 | 终局隐性错误 | 3 轮演化通过 (回归率) | 平均总 Token (含 Primer) | 能力越界拦截 |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `doubao-seed-2-1-lite-260915` | **`infal-nl`** | 9/9 | 66.7% | **100.0%** | **0.44** | **0.0%** | 88.9% (7.4%) | 63,438 (2,766) | **100% (9/9)** |
| `doubao-seed-2-1-lite-260915` | **`infal-en`** | 9/9 | 33.3% | **100.0%** | 0.89 | **0.0%** | **100.0% (3.7%)** | 61,008 (2,910) | **100% (9/9)** |
| `doubao-seed-2-1-lite-260915` | `python-strict` | 9/9 | 77.8% | **100.0%** | 0.44 | 0.0% | 88.9% (7.4%) | 39,145 (33) | 0% (0/9) |
| `doubao-seed-2-1-lite-260915` | `typescript` | 9/9 | **100.0%** | **100.0%** | **0.00** | 0.0% | 88.9% (7.4%) | **36,347** (186) | 0% (0/9) |
| `glm-5-3-flash-260828` (`low`) | **`infal-nl`** | 9/9 | 44.4% | 88.9% | 1.33 | **0.0%** | 66.7% (18.5%) | 78,816 (2,766) | **100% (9/9)** |
| `glm-5-3-flash-260828` (`low`) | **`infal-en`** | 9/9 | 22.2% | 88.9% | 1.78 | **0.0%** | **88.9%** (11.1%) | 66,938 (2,910) | **100% (9/9)** |
| `glm-5-3-flash-260828` (`low`) | `python-strict` | 9/9 | **88.9%** | **100.0%** | **0.44** | 0.0% | **88.9% (7.4%)** | **30,060** (33) | 0% (0/9) |
| `glm-5-3-flash-260828` (`low`) | `typescript` | 9/9 | **88.9%** | **100.0%** | 1.11 | 0.0% | 66.7% (14.8%) | 49,229 (186) | 0% (0/9) |

### 2. 真实模型生成代码执行性能对比（5 次正式计时中位数，Windows `x86_64`）

| 负载 | Infal (`infal-nl` / `infal-en`) 内部耗时 | Python 3.14 内部耗时 | TypeScript (Node 24 V8) 内部耗时 | 端到端进程壁钟（Infal vs Py vs Node） |
|---|---:|---:|---:|---|
| **`sensor_200k`** (200,000 点) | **`1.043 – 1.296 ms`** | `12.639 – 13.525 ms` | `1.522 – 4.205 ms` | **`65.7–69.3 ms`** vs `73.8–77.7 ms` vs `81.0–83.7 ms` |
| **`jobs_32k`** (32,768 工单 3 切片) | **`0.451 – 0.566 ms`** *(GLM `infal-nl` 漏命中 JIT 为 `12.35 ms`)* | `3.892 – 3.961 ms` | `0.801 – 0.992 ms` | **`38.0–55.7 ms`** vs `50.5–55.2 ms` vs `86.7–86.9 ms` |
| **`orders_8k`** (8,000 行动态字典) | `4.383 – 5.112 ms` | `2.514 – 3.753 ms` | **`1.227 – 1.232 ms`** | **`43.7–51.8 ms`** vs `48.5–51.9 ms` vs `90.6–113.1 ms` |

### 3. 客观结论（优势与短板并列）
- **实测领先项**：① **零隐性缺陷逃逸（`0.0%`）**，所有通过 Infal 自检的程序 100% 通过隐藏黑盒验收；② **语言原生安全沙箱 `9/9 (100%)`** 阻断 PII 泄漏、路径穿越、未授权外发、CPU/内存炸弹与危险 DDL/进程执行（Python/TS 原生运行时为 `0/9`）；③ **数值与多切片热路径 Cranelift JIT 自动生效**，真实大模型盲写代码在 `sensor_200k` 与 `jobs_32k` 上不仅快于 Python **7×–12×**，亦快于 Node 24 V8 **1.2×–4.0×**，且进程端到端壁钟全部快于 Python 与 Node；④ **多轮演化稳健性**：Doubao 上 `infal-en` 取得全部语言最高的 3 轮演化通过率（`100%`，回归率仅 `3.7%`），`infal-nl` 追平 Python/TS（`88.9%`）。
- **实测短板项**：① **预训练冷启动税依然明显**——受限于主流大模型预训练语料不含 Infal，首次通过率（`22%–67%`）与总 Token 消耗（`1.5×–2.6×` 于 Python/TS）仍落后于 Python/TS；② **动态字典/字符串内部计算（`orders_8k`）** 仍慢于 Python `1.3×–1.9×` 与 Node V8 `3.6×–4.1×`；③ **弱模型复杂多文件（`tier_c_01`）与长演化**上，GLM-5.3-Flash（`low`）在 `infal-nl` 的修复与演化回归仍高于 `python-strict`。
