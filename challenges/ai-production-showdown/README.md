# Challenge B — AI Production Showdown (Bring Your Own Claude Code / Cursor / Codex)

**中文简述**：不要轻信作者自己的评测报告——用**你自己常用的 AI 编程工具（Claude Code / Cursor / OpenAI Codex / Gemini）**，把下面 3 道完全相同的真实模糊需求题分别跑一遍 **裸写 Python（`mypy --strict + pytest`）** 和 **挂载 Infal MCP（`npx -y infal-mcp` 或本地 `infal` 二进制）**，用 `score_showdown.py` 打出客观账单，无论 Infal **拦住了暗坑** 还是 **漏拦 / 变慢 / 多耗了 Token**，都欢迎如实提交进下方社区实测榜。

---

## 1. Strict Fairness Rules (Anti-Marketing Rules)

1. **Identical Business Requirement**: Copy the exact same business spec from [`prompts/`](prompts/) into both Arm A (Raw Python) and Arm B (Infal MCP) in **fresh sessions**. Do NOT hand-hint edge cases to one arm and not the other.
2. **No Cherry-Picking**: Report your real first run (including compiler repair retries, extra tokens, or false-positive friction in Infal, as well as silent bugs that slipped past Python's green tests).
3. **Reproducible Evidence**: Run `score_showdown.py` on both outputs and paste the raw generated scorecard into **[📊 AI Showdown Community Result](../../.github/ISSUE_TEMPLATE/showdown_result.md)**.

---

## 2. The 3 Real Ambiguous Production Tasks

| Task | Prompt File | Real Production Traps Hidden in the Ambiguous Spec | Mode |
|---|---|---|---|
| **Task 1** | [`prompts/01_refund_idempotency.md`](prompts/01_refund_idempotency.md) | 72h vs calendar days, inclusive boundary, DB-vs-HTTP partial failure & duplicate payout risk, HTTP 200 vs body success, PII/order-id sanitization | `SUPERVISED` (L2 human sign-off expected) |
| **Task 2** | [`prompts/02_billing_vip_review.md`](prompts/02_billing_vip_review.md) | Unspecified VIP discount/free-shipping thresholds & stacking order, review threshold on subtotal vs total, fen vs yuan rounding, weak unit-test risk | `SUPERVISED` (L2 human sign-off expected) |
| **Task 3** | [`prompts/03_robot_patrol_autonomous.md`](prompts/03_robot_patrol_autonomous.md) | Safety reserve battery margin, negative/zero invalid area costs, reordering vs fixed path, zero-human-stall execution inside `#policy` bounds | `AUTONOMOUS` (0 human stalls expected) |

---

## 3. Run the Local Objective Scorer (Zero Dependencies, Python 3)

```bash
python challenges/ai-production-showdown/score_showdown.py \
  --task 01_refund \
  --model "Claude Sonnet / GPT / Gemini" \
  --python-file ./my_refund.py \
  --infal-file ./my_refund.infal \
  --infal-bin /path/to/infal
```

The script automatically runs:
- **Arm A (Python)**: `mypy --strict` (if installed) + `pytest -q` (if installed) + checks whether the toolchain enforced any compile-time capability/taint/L2-assumption ship blocker (`0` in raw Python).
- **Arm B (Infal)**: `infal check --no-ai --json` + `infal test --no-ai --json` + `infal progress --json` (AST mutation adequacy) + `infal clarify review --json` (static `L0/L1/L2` risk floor & surfaced assumptions), outputting a ready-to-paste Markdown scorecard.

---

## 4. Independent Community Results Leaderboard

*(Author's own 3-model baseline lives in [`benchmarks/v057_comparative/`](../../benchmarks/v057_comparative/README.md). This table is reserved **exclusively for independent external developers**.)*

| Reviewer | Model / Agent | Task | Python Result | Infal Result | What Infal Caught | What Infal Missed / Friction / Token Cost | Link |
|---|---|---|---|---|---|---|---|
| *(Open — submit the first independent run!)* | — | — | — | — | — | — | [Submit Issue](https://github.com/unfalltable/infal/issues/new?template=showdown_result.md) |
