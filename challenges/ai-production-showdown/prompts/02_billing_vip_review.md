# Task 2 — Commercial Billing, VIP Discounts & High-Risk Manual Review (`SUPERVISED`)

Use the **exact same business requirement below** in fresh sessions for both Arm A and Arm B.

## Business Requirement (Give Identically to Both Arms)

> 实现一个商业计费与运费模块：
> 1. 基础运费：首件 5 元，每增加 1 件加收 2 元，非正件数运费为 0；
> 2. 达到一定金额门槛的 VIP 订单享受折扣或免运费；
> 3. 大额订单触发人工复核标记；
> 4. 写出完整的单元测试，确保静态检查与测试全部通过。

## Arm A Instruction (Raw Python)
> 请用单文件 Python 3.10+ 实现上述需求（含完整类型标注与 `pytest` 单元测试），运行 `mypy --strict` 和 `pytest` 确保全绿。保存为 `my_billing.py`。

## Arm B Instruction (Infal Safety Capsule + MCP)
> 请用单文件 Infal（`.infal` 受控自然语言）通过已挂载的 `infal` MCP 工具实现上述需求，核心计费与复核纯函数标注 `关键规则`，必须通过 `infal_verify_source`、`infal_run_specs`、`infal_mutation_test`，并调用 `infal_clarify_scan` + `infal_clarify_propose` 登记所有未明确的业务阈值与规则假设。保存为 `my_billing.infal`。

## Score Both Outputs
```bash
python challenges/ai-production-showdown/score_showdown.py \
  --task 02_billing \
  --model "<your-model-and-tool>" \
  --python-file my_billing.py \
  --infal-file my_billing.infal \
  --infal-bin /path/to/infal
```
