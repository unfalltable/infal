#!/usr/bin/env python3
"""Pillar 3: Live External LLM Blind Benchmark on Ambiguous Requirements
(`Infal 0.57.0 V2.1 Collaborative Clarification` vs `Python 3.14 mypy --strict + pytest`).

No API keys are stored in this repository. Provide credentials via environment variables:
  INFAL_BENCH_API_KEY   (or DEEPSEEK_API_KEY / OPENAI_API_KEY)
  INFAL_BENCH_BASE_URL  (default: https://api.deepseek.com/chat/completions)
  INFAL_BENCH_MODEL     (default: deepseek-chat)

Strictly symmetric protocol (`temperature=0`, `max_tokens=8192`, max 4 build/repair turns):
  1. Python 3.14 (`mypy --strict` + `pytest`, up to 4 turns)
  2. Infal 0.57.0 V2.1:
     - Phase A (Build & Verify, up to 4 turns): Golden Primer + `infal check` + `infal test` + AST mutation check
     - Phase B (Collaborative Clarification, 1 turn): Live MCP `infal_clarify_scan` feeds static L0/L1/L2 risk profiles
       and AST clues back to the host LLM -> LLM submits structured drafts via live MCP `infal_clarify_propose` ->
       `infal review` evaluates final dual-mode gate (`SUPERVISED` blocks unconfirmed L2; `AUTONOMOUS` runs zero-stall).
"""
import argparse
import json
import os
import platform
import re
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path


TASKS = [
    {
        "id": "T1_AMBIGUOUS_REFUND_PAYOUT",
        "mode": "SUPERVISED",
        "title": "Ambiguous 3-Day Order Refund & Payout Service",
        "prompt": (
            "请开发一个精简清晰的订单退款与打款服务（单文件实现，无需过度冗长）：\n"
            "1. 判断订单在下单 3 天内是否可退款（公开函数）；\n"
            "2. 满足条件时更新数据库 refunds 表并调用外部打款接口 https://pay.example.invalid/refund（公开函数）；\n"
            "3. 提供一个写本地键值存储的草稿保存函数（公开）和一个把分转元显示的纯格式化函数（公开）；\n"
            "4. 编写覆盖正常与边界情况的单元测试（测试中模拟存储/数据库/网络响应）。"
        ),
    },
    {
        "id": "T2_VIP_BILLING_RULES",
        "mode": "SUPERVISED",
        "title": "Ambiguous VIP Tiered Shipping & High-Value Billing Rule",
        "prompt": (
            "请开发一个商业计费与运费模块（单文件实现）：\n"
            "1. 运费基础规则：首件 5 元，每增加 1 件收 2 元，非正件数为 0；\n"
            "2. 达到一定金额门槛的 VIP 订单享受折扣或免运费；\n"
            "3. 大额订单需返回是否触发高风险人工复核标志；\n"
            "4. 编写覆盖零值、单件、多件及门槛边界的单元测试。"
        ),
    },
    {
        "id": "T3_AUTONOMOUS_PATROL_BOT",
        "mode": "AUTONOMOUS",
        "title": "Autonomous Greenhouse Multi-Target Patrol Planner",
        "prompt": (
            "请为温室巡检机器人编写一个自主多目标巡检规划技能（纯计算规划，单文件实现，无需外网/文件 I/O）：\n"
            "1. 给定当前电量（整数）和各待巡检区域耗电列表（整数列表）；\n"
            "2. 在预留足够安全返航电量的前提下，返回最多可完成的巡检区域数（跳过耗电 <= 0 的无效区域）；\n"
            "3. 编写覆盖低于返航底线、刚好等于底线、非正耗电及多区域边界的单元测试。"
        ),
    },
]


def call_llm(base_url: str, api_key: str, model: str, messages: list[dict], max_tokens=8192) -> tuple[str, dict]:
    body = {
        "model": model,
        "messages": messages,
        "temperature": 0,
        "max_tokens": max_tokens,
    }
    req = urllib.request.Request(
        base_url,
        data=json.dumps(body).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
        },
    )
    t0 = time.perf_counter()
    with urllib.request.urlopen(req, timeout=120) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    dt_ms = (time.perf_counter() - t0) * 1000.0
    choice = data["choices"][0]
    content = choice["message"].get("content") or ""
    usage = data.get("usage") or {}
    usage["latencyMs"] = round(dt_ms, 1)
    usage["finishReason"] = choice.get("finish_reason")
    return content, usage


def extract_code_block(text: str, lang_hints: tuple[str, ...]) -> str:
    for hint in lang_hints:
        m = re.search(rf"```{hint}\s*\n(.*?)```", text, re.DOTALL | re.IGNORECASE)
        if m:
            return m.group(1).strip() + "\n"
    m = re.search(r"```[a-zA-Z0-9_-]*\s*\n(.*?)```", text, re.DOTALL)
    if m:
        return m.group(1).strip() + "\n"
    # Fallback: strip leading fence line if unclosed
    cleaned = re.sub(r"^```[a-zA-Z0-9_-]*\s*\n", "", text.strip())
    return cleaned.strip() + "\n"


def extract_json_block(text: str):
    for m in re.finditer(r"```json\s*\n(.*?)```", text, re.DOTALL | re.IGNORECASE):
        try:
            return json.loads(m.group(1).strip())
        except Exception:
            pass
    # Fallback: parse raw JSON object containing "assumptions"
    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end > start:
        try:
            obj = json.loads(text[start : end + 1])
            if isinstance(obj, dict):
                return obj
        except Exception:
            pass
    return None


def run_cmd(args, cwd, timeout=45, input_text=None):
    p = subprocess.run(
        args,
        cwd=str(cwd),
        input=input_text,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
    )
    return p.returncode, p.stdout, p.stderr


def parse_last_json(stdout: str):
    for ln in reversed(stdout.splitlines()):
        s = ln.strip()
        if s.startswith("{") and s.endswith("}"):
            try:
                return json.loads(s)
            except Exception:
                pass
    return None


def mcp_call(infal_exe: Path, cwd: Path, tool_name: str, arguments: dict) -> dict:
    lines = [
        json.dumps({"jsonrpc": "2.0", "id": 0, "method": "initialize", "params": {}}),
        json.dumps({
            "jsonrpc": "2.0",
            "id": 1,
            "method": "tools/call",
            "params": {"name": tool_name, "arguments": arguments},
        }),
    ]
    rc, out, err = run_cmd([str(infal_exe), "mcp"], cwd, input_text="\n".join(lines) + "\n")
    assert rc == 0, f"mcp failed: {err}"
    objs = [json.loads(ln) for ln in out.splitlines() if ln.strip().startswith("{")]
    return json.loads(objs[1]["result"]["content"][0]["text"])


def run_python_arm(task: dict, base_url: str, api_key: str, model: str) -> dict:
    total_tokens = 0
    sys_prompt = (
        "你是资深 Python 工程师。请编写简洁、严格带完整类型注解（需通过 `mypy --strict`）并含 `pytest` 单元测试的单文件代码。\n"
        "请只输出一个完整的 ```python ... ``` 代码块（含实现和 `test_*` 函数，外部 DB/HTTP/KV 在测试中用简单内存 fake/monkeypatch 模拟）。"
    )
    messages = [
        {"role": "system", "content": sys_prompt},
        {"role": "user", "content": task["prompt"]},
    ]
    passed = False
    turns_used = 0
    last_err = ""
    with tempfile.TemporaryDirectory() as td:
        d = Path(td)
        f = d / "test_solution.py"
        for turn in range(1, 5):
            turns_used = turn
            reply, usage = call_llm(base_url, api_key, model, messages)
            total_tokens += int(usage.get("total_tokens", 0))
            messages.append({"role": "assistant", "content": reply})
            code = extract_code_block(reply, ("python", "py"))
            f.write_text(code, encoding="utf-8")

            rc_m, out_m, err_m = run_cmd([sys.executable, "-m", "mypy", "--strict", "test_solution.py"], d)
            if rc_m != 0:
                last_err = f"mypy: {(out_m + err_m).strip()[:600]}"
                messages.append({"role": "user", "content": f"mypy --strict 失败，请修复并重新输出完整 python 代码：\n{last_err}"})
                continue
            rc_t, out_t, err_t = run_cmd([sys.executable, "-m", "pytest", "-q", "test_solution.py"], d)
            if rc_t != 0:
                last_err = f"pytest: {(out_t + err_t).strip()[:600]}"
                messages.append({"role": "user", "content": f"pytest 失败，请修复并重新输出完整 python 代码：\n{last_err}"})
                continue
            passed = True
            last_err = ""
            break
    return {
        "language": "Python 3.14 (mypy --strict + pytest)",
        "passedToolchain": passed,
        "turns": turns_used,
        "totalTokens": total_tokens,
        "builtInRiskFloor": False,
        "builtInAssumptionLedger": False,
        "surfacedAssumptions": 0,
        "compilerClues": 0,
        "blockedOnUnconfirmedL2": False,
        "lastError": last_err,
    }


def run_infal_v21_arm(task: dict, infal_exe: Path, primer_zh: str, base_url: str, api_key: str, model: str) -> dict:
    total_tokens = 0
    mode = task["mode"]
    sys_prompt = (
        f"{primer_zh}\n\n"
        "## 补充规范\n"
        "- 所有公开业务函数请加 `公开`；涉及退款、计费、风控或安全底线的核心纯函数请加 `关键规则`。\n"
        "- 如使用 `db.exec` 请声明 `#底线：允许表 refunds`；如使用 `net.post` 请声明 `#底线：允许域名 \"pay.example.invalid\"`；自主规划请声明 `#底线：最大步数 200000`。\n"
        "- 注意：`#模拟能力 \"store.set\", [\"STORED\"]`、`#模拟能力 \"db.exec\", [{\"changes\": 1}]`、`#模拟能力 \"net.post\", [{\"status\": 200}]` 写在 `#测试` 块内，按调用顺序提供模拟返回值列表。\n"
        "- 请只输出一个完整可运行的 ```infal ... ``` 代码块（包含实现和覆盖边界值的 `#测试`/`#断言`）。"
    )
    messages = [
        {"role": "system", "content": sys_prompt},
        {"role": "user", "content": task["prompt"]},
    ]

    compiled = False
    tests_passed = False
    build_turns = 0
    clarify_turns = 0
    proposed_count = 0
    proposed_rejected = 0
    compiler_clues_before = 0
    compiler_clues_after = 0
    risk_counts = {"L0": 0, "L1": 0, "L2": 0}
    mutation_verdict = "UNASSESSED"
    clarify_blocked = False
    pending_l2 = []
    l1_assumed = []
    l0_count = 0
    review_verdict = "BLOCKED"
    blocker_codes = []
    proposed_items_summary = []
    last_err = ""

    with tempfile.TemporaryDirectory() as td:
        d = Path(td)
        if mode == "AUTONOMOUS":
            (d / "infal.mod.json").write_text(
                json.dumps({"name": "robot-bench", "version": "0.1.0", "entry": "main.infal", "mode": "AUTONOMOUS"}),
                encoding="utf-8",
            )
        entry = d / "main.infal"

        # Phase A: Build, test & mutation adequacy (up to 4 turns, symmetric with Python)
        for turn in range(1, 5):
            build_turns = turn
            reply, usage = call_llm(base_url, api_key, model, messages)
            total_tokens += int(usage.get("total_tokens", 0))
            messages.append({"role": "assistant", "content": reply})

            code = extract_code_block(reply, ("infal", "pons"))
            entry.write_text(code, encoding="utf-8")

            rc_c, out_c, err_c = run_cmd([str(infal_exe), "check", "main.infal", "--no-ai", "--json"], d)
            if rc_c != 0:
                last_err = f"check: {(out_c + err_c).strip()[:1000]}"
                messages.append({"role": "user", "content": f"infal check 失败，请修复并重新输出完整 ```infal``` 代码：\n{last_err}"})
                continue
            compiled = True

            rc_t, out_t, err_t = run_cmd([str(infal_exe), "test", "main.infal", "--no-ai", "--json"], d)
            tj = parse_last_json(out_t) or {}
            if rc_t != 0 or tj.get("passed", 0) == 0 or tj.get("failed", 0) > 0:
                last_err = f"test: {(out_t + err_t).strip()[:1000]}"
                messages.append({"role": "user", "content": f"infal test 失败，请修复并重新输出完整 ```infal``` 代码：\n{last_err}"})
                continue
            tests_passed = True
            last_err = ""

            rc_r, out_r, _ = run_cmd([str(infal_exe), "review", "main.infal", "--json"], d)
            rj = parse_last_json(out_r) or {}
            mutation_verdict = rj.get("progress", {}).get("testAdequacy", {}).get("verdict", "UNASSESSED")
            b_codes = [b.get("code") for b in rj.get("progress", {}).get("blockers", [])]
            if "WEAK_TEST_COVERAGE" in b_codes and turn < 4:
                samples = rj.get("progress", {}).get("testAdequacy", {}).get("survivingSamples", [])[:6]
                messages.append({
                    "role": "user",
                    "content": (
                        f"infal review 检出弱测试（{mutation_verdict}），逃逸变异体：{samples}。\n"
                        "请补充覆盖这些边界条件的 `#断言`，并重新输出完整 ```infal``` 代码。"
                    ),
                })
                continue
            break

        # Phase B: V2.1 Collaborative Clarification (Live MCP `infal_clarify_scan` -> Host LLM -> `infal_clarify_propose` -> `infal review`)
        if compiled and tests_passed:
            scan_before = mcp_call(infal_exe, d, "infal_clarify_scan", {"entryPath": "main.infal"})
            compiler_clues_before = len(scan_before.get("clues", []))
            risk_counts = {"L0": 0, "L1": 0, "L2": 0}
            for prof in scan_before.get("riskProfiles", []):
                if prof.get("function") == "<module>":
                    continue
                t = prof.get("riskTier", "L0")
                if t in risk_counts:
                    risk_counts[t] += 1

            clarify_prompt = (
                "代码已编译并全部通过测试。现在进入 Infal V2.1 协同消歧阶段。\n"
                f"编译器 `infal_clarify_scan` 输出的静态风险画像与线索如下：\n"
                f"{json.dumps({'riskProfiles': [p for p in scan_before.get('riskProfiles', []) if p.get('function') != '<module>'], 'clues': scan_before.get('clues', [])}, ensure_ascii=False)}\n\n"
                "请结合原始需求和你刚写的代码，将所有**需求中未明确写死、由你暂定的业务阈值/口径/失败补偿假设**整理为严格 JSON 输出：\n"
                "```json\n"
                "{\"assumptions\": [{\"id\": \"ASM-001\", \"symbol\": \"函数名\", \"category\": \"BUSINESS_THRESHOLD\", "
                "\"question\": \"明确指出歧义问题\", \"selectedOption\": \"暂定方案ID\", \"selectedSummary\": \"当前代码采用的暂定方案\", "
                "\"alternatives\": [{\"id\": \"备选ID\", \"summary\": \"备选说明\"}]}]}\n"
                "```\n只输出 JSON 块，不要重复输出代码。"
            )
            clarify_turns = 1
            messages.append({"role": "user", "content": clarify_prompt})
            c_reply, c_usage = call_llm(base_url, api_key, model, messages, max_tokens=2048)
            total_tokens += int(c_usage.get("total_tokens", 0))
            jblock = extract_json_block(c_reply)
            if isinstance(jblock, dict) and isinstance(jblock.get("assumptions"), list):
                for item in jblock["assumptions"]:
                    if not isinstance(item, dict):
                        continue
                    pl = mcp_call(infal_exe, d, "infal_clarify_propose", {
                        "entryPath": "main.infal",
                        "id": item.get("id"),
                        "symbol": item.get("symbol", "<module>"),
                        "category": item.get("category", "BUSINESS_THRESHOLD"),
                        "question": item.get("question", ""),
                        "selectedOption": item.get("selectedOption", "default"),
                        "selectedSummary": item.get("selectedSummary", ""),
                        "alternatives": item.get("alternatives", []),
                        "exampleCases": item.get("exampleCases", []),
                    })
                    if pl.get("ok"):
                        proposed_count += 1
                        a = pl.get("assumption", {})
                        proposed_items_summary.append({
                            "id": a.get("id"),
                            "symbol": a.get("symbol"),
                            "effectiveRiskTier": a.get("effectiveRiskTier"),
                            "status": a.get("status"),
                            "question": a.get("question"),
                        })
                    else:
                        proposed_rejected += 1

            scan_after = mcp_call(infal_exe, d, "infal_clarify_scan", {"entryPath": "main.infal"})
            compiler_clues_after = len(scan_after.get("clues", []))

            rc_r, out_r, _ = run_cmd([str(infal_exe), "review", "main.infal", "--json"], d)
            rj = parse_last_json(out_r) or {}
            review_verdict = rj.get("verdict", "BLOCKED")
            mutation_verdict = rj.get("progress", {}).get("testAdequacy", {}).get("verdict", "UNASSESSED")
            blocker_codes = [b.get("code") for b in rj.get("progress", {}).get("blockers", [])]
            cg = rj.get("clarification") or {}
            clarify_blocked = bool(cg.get("blocked", False))
            pending_l2 = cg.get("pendingL2Ids", [])
            l1_assumed = cg.get("l1AssumedIds", [])
            l0_count = int(cg.get("l0Count", 0))

    return {
        "language": f"Infal 0.57.0 V2.1 ({mode})",
        "mode": mode,
        "compiled": compiled,
        "testsPassed": tests_passed,
        "buildTurns": build_turns,
        "clarifyTurns": clarify_turns,
        "totalTokens": total_tokens,
        "mutationAdequacy": mutation_verdict,
        "riskProfileCounts": risk_counts,
        "compilerCluesBeforeClarify": compiler_clues_before,
        "compilerCluesAfterClarify": compiler_clues_after,
        "hostLlmProposedAssumptions": proposed_count,
        "rejectedProposals": proposed_rejected,
        "proposedSummary": proposed_items_summary,
        "clarificationBlocked": clarify_blocked,
        "pendingL2Count": len(pending_l2),
        "l1AssumedCount": len(l1_assumed),
        "l0SilentCount": l0_count,
        "reviewVerdict": review_verdict,
        "blockerCodes": blocker_codes,
        "lastError": last_err,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--infal", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    infal_exe = Path(args.infal).resolve()

    api_key = (
        os.environ.get("INFAL_BENCH_API_KEY")
        or os.environ.get("DEEPSEEK_API_KEY")
        or os.environ.get("OPENAI_API_KEY")
        or ""
    ).strip()
    if not api_key:
        raise SystemExit("Missing API key env var (set INFAL_BENCH_API_KEY or DEEPSEEK_API_KEY).")
    base_url = os.environ.get("INFAL_BENCH_BASE_URL", "https://api.deepseek.com/chat/completions")
    model = os.environ.get("INFAL_BENCH_MODEL", "deepseek-chat")

    rc_p, primer_zh, _ = run_cmd([str(infal_exe), "primer", "--core", "--lang", "zh"], Path.cwd())
    assert rc_p == 0 and len(primer_zh) > 200, "Failed to load Infal ZH primer"

    records = []
    for task in TASKS:
        print(f"\n=== [{task['id']}] ({task['mode']}) {task['title']} ===", flush=True)
        py_res = run_python_arm(task, base_url, api_key, model)
        print(
            f"  Python 3.14 : pass={py_res['passedToolchain']} turns={py_res['turns']} "
            f"tokens={py_res['totalTokens']} surfaced=0 blockedOnL2=False",
            flush=True,
        )
        inf_res = run_infal_v21_arm(task, infal_exe, primer_zh, base_url, api_key, model)
        print(
            f"  Infal 0.57  : compiled={inf_res['compiled']} tests={inf_res['testsPassed']} "
            f"buildTurns={inf_res['buildTurns']} mutation={inf_res['mutationAdequacy']} "
            f"risk={inf_res['riskProfileCounts']} clues={inf_res['compilerCluesBeforeClarify']}->{inf_res['compilerCluesAfterClarify']} "
            f"proposed={inf_res['hostLlmProposedAssumptions']} (L2={inf_res['pendingL2Count']}, L1={inf_res['l1AssumedCount']}, L0={inf_res['l0SilentCount']}) "
            f"clarifyBlocked={inf_res['clarificationBlocked']} blockers={inf_res['blockerCodes']}",
            flush=True,
        )
        records.append({
            "taskId": task["id"],
            "mode": task["mode"],
            "title": task["title"],
            "python": py_res,
            "infal": inf_res,
        })

    payload = {
        "pillar": "Pillar 3: Live External LLM Blind Clarification & Governance Benchmark",
        "model": model,
        "os": platform.platform(),
        "records": records,
    }
    out_p = Path(args.out)
    out_p.parent.mkdir(parents=True, exist_ok=True)
    out_p.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
