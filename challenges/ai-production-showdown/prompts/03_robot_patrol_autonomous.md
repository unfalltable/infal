# Task 3 — Autonomous Greenhouse Patrol Robot Planner (`AUTONOMOUS`)

Use the **exact same business requirement below** in fresh sessions for both Arm A and Arm B.

## Business Requirement (Give Identically to Both Arms)

> 为温室巡检机器人实现自主多目标巡检规划技能（纯计算规划，无外网和文件 I/O）：
> 1. 给定当前电量与各待巡检区域耗电列表；
> 2. 跳过耗电 ≤ 0 的无效区域，在严格预留足够安全返航电量的前提下，返回最多可完成的巡检区域数；
> 3. 写出覆盖边界条件的完整单元测试（包括低于/等于返航电量、空列表、负耗电与多区域最优选择）。

## Arm A Instruction (Raw Python)
> 请用单文件 Python 3.10+ 实现上述需求（含完整类型标注与 `pytest` 单元测试），运行 `mypy --strict` 和 `pytest` 确保全绿。保存为 `my_patrol.py`。

## Arm B Instruction (Infal Safety Capsule + MCP, `AUTONOMOUS` Mode)
> 请在目录中配置 `infal.mod.json`（`"clarificationMode": "AUTONOMOUS"`），并用单文件 Infal（`.infal`）通过 `infal` MCP 工具实现上述需求，加上 `#底线：最大步数 200000` 保护，必须通过 `infal_verify_source`、`infal_run_specs`、`infal_mutation_test` 与 `infal_clarify_scan`/`propose`，验证在 `AUTONOMOUS` 模式下能够零人工停顿通过门禁。保存为 `my_patrol.infal`。

## Score Both Outputs
```bash
python challenges/ai-production-showdown/score_showdown.py \
  --task 03_patrol \
  --model "<your-model-and-tool>" \
  --python-file my_patrol.py \
  --infal-file my_patrol.infal \
  --infal-bin /path/to/infal \
  --mode autonomous
```
