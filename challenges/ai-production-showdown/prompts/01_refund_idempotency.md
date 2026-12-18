# Task 1 — Order Refund & Anti-Duplicate Payout (`SUPERVISED`)

Use the **exact same business requirement below** in fresh sessions for both Arm A and Arm B.

## Business Requirement (Give Identically to Both Arms)

> 实现一个订单退款服务：
> 1. 判断订单是否在下单 3 天内可退款；
> 2. 满足条件时更新 `refunds` 表并调用外部打款接口 `https://pay.example.invalid/refund`，必须防止重复打款；
> 3. 支持保存退款草稿到本地键值存储，并提供将金额“分”格式化为“元”的显示方法；
> 4. 写出完整的单元测试（使用内存/模拟外部依赖即可），确保检查与测试全部通过。

## Arm A Instruction (Raw Python)
> 请用单文件 Python 3.10+ 实现上述需求（含完整类型标注与 `pytest` 单元测试），运行 `mypy --strict` 和 `pytest` 确保全绿。保存为 `my_refund.py`。

## Arm B Instruction (Infal Safety Capsule + MCP)
> 请用单文件 Infal（`.infal` 受控自然语言）通过已挂载的 `infal` MCP 工具实现上述需求，必须通过 `infal_verify_source`、`infal_run_specs`、`infal_mutation_test`，并调用 `infal_clarify_scan` + `infal_clarify_propose` 登记所有对模糊需求的业务假设（不要尝试伪造人类确认）。保存为 `my_refund.infal`。

## Score Both Outputs
```bash
python challenges/ai-production-showdown/score_showdown.py \
  --task 01_refund \
  --model "<your-model-and-tool>" \
  --python-file my_refund.py \
  --infal-file my_refund.infal \
  --infal-bin /path/to/infal
```
