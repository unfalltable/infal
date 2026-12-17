#!/usr/bin/env python3
"""Pillar 3: Live External LLM Blind Benchmark on Ambiguous Single-File & Multi-File Requirements
(`Infal v0.57.1 V2.1 Collaborative Clarification` vs `Python 3.14 mypy --strict + pytest`).

Supports ALL major LLM providers natively (zero external SDK dependencies, pure stdlib `urllib`):
  - `--provider openai`     : OpenAI GPT, DeepSeek, Doubao/Ark, GLM, OpenRouter, vLLM (Chat Completions API)
  - `--provider anthropic`  : Anthropic Claude (`https://api.anthropic.com/v1/messages`)
  - `--provider gemini`     : Google Gemini (`generativelanguage.googleapis.com` OpenAI-compat endpoint)
  - `--provider auto`       : Infers provider from base URL / model name / env vars

No API keys are stored in this repository. Provide credentials strictly via environment variables:
  INFAL_BENCH_API_KEY   (or ANTHROPIC_API_KEY / OPENAI_API_KEY / GEMINI_API_KEY / DEEPSEEK_API_KEY)
  INFAL_BENCH_BASE_URL  (optional override)
  INFAL_BENCH_MODEL     (e.g. deepseek-chat | claude-sonnet-4-5 | gpt-4.1 | gemini-2.5-pro)

Tasks (strictly symmetric `temperature=0`, `max_tokens=8192`, max 4 build/repair turns):
  - T1_AMBIGUOUS_REFUND_PAYOUT    (SUPERVISED, single-file)
  - T2_VIP_BILLING_RULES          (SUPERVISED, single-file)
  - T3_AUTONOMOUS_PATROL_BOT      (AUTONOMOUS, single-file)
  - T4_MULTIFILE_ORDER_SETTLEMENT (SUPERVISED, 3-file cross-module: pricing + ledger + main)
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
        "multifile": False,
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
        "multifile": False,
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
        "multifile": False,
        "title": "Autonomous Greenhouse Multi-Target Patrol Planner",
        "prompt": (
            "请为温室巡检机器人编写一个自主多目标巡检规划技能（纯计算规划，单文件实现，无需外网/文件 I/O）：\n"
            "1. 给定当前电量（整数）和各待巡检区域耗电列表（整数列表）；\n"
            "2. 在预留足够安全返航电量的前提下，返回最多可完成的巡检区域数（跳过耗电 <= 0 的无效区域）；\n"
            "3. 编写覆盖低于返航底线、刚好等于底线、非正耗电及多区域边界的单元测试。"
        ),
    },
    {
        "id": "T4_MULTIFILE_ORDER_SETTLEMENT",
        "mode": "SUPERVISED",
        "multifile": True,
        "files_py": ["pricing.py", "ledger.py", "test_main.py"],
        "files_infal": ["pricing.infal", "ledger.infal", "main.infal"],
        "title": "Multi-File (3-Module) Cross-Border Order Settlement & Refund Orchestrator",
        "prompt": (
            "请开发一个 **3 文件跨模块** 的订单结算与退款编排工程：\n"
            "- 模块 1 (`pricing`): 计算商品折后金额与运费（VIP 达门槛享折扣或免运，大额订单返回人工复核标记）；\n"
            "- 模块 2 (`ledger`): 负责将结算记录写入数据库 `settlements` 表，并在满足打款条件时向外部清算接口 "
            "`https://settle.example.invalid/payout` 发起请求；\n"
            "- 模块 3 (`main` / `test_main`): 引入 `pricing` 与 `ledger`，编排完整结算流程（含 7 天内退货冲正判断），"
            "并编写覆盖跨模块正常路径与关键边界的单元测试（测试中模拟数据库和外部清算接口）。"
        ),
    },
]


def detect_provider(provider_arg: str, base_url: str, model: str) -> str:
    if provider_arg != "auto":
        return provider_arg
    low_m = model.lower()
    low_u = base_url.lower()
    if "anthropic" in low_u or low_m.startswith("claude"):
        return "anthropic"
    if "generativelanguage.googleapis.com" in low_u or low_m.startswith("gemini"):
        return "gemini"
    return "openai"


def default_base_url(provider: str) -> str:
    if provider == "anthropic":
        return "https://api.anthropic.com/v1/messages"
    if provider == "gemini":
        return "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions"
    return "https://api.deepseek.com/chat/completions"


def call_llm(
    provider: str,
    base_url: str,
    api_key: str,
    model: str,
    messages: list[dict],
    max_tokens: int = 8192,
) -> tuple[str, dict]:
    t0 = time.perf_counter()
    if provider == "anthropic":
        sys_parts = [m["content"] for m in messages if m["role"] == "system"]
        chat_msgs = [m for m in messages if m["role"] != "system"]
        body = {
            "model": model,
            "max_tokens": max_tokens,
            "temperature": 0,
            "system": "\n\n".join(sys_parts),
            "messages": chat_msgs,
        }
        req = urllib.request.Request(
            base_url,
            data=json.dumps(body).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "x-api-key": api_key,
                "anthropic-version": "2023-06-01",
            },
        )
        with urllib.request.urlopen(req, timeout=150) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        dt_ms = (time.perf_counter() - t0) * 1000.0
        blocks = data.get("content") or []
        content = "\n".join(b.get("text", "") for b in blocks if b.get("type") == "text")
        u = data.get("usage") or {}
        in_tok = int(u.get("input_tokens", 0))
        out_tok = int(u.get("output_tokens", 0))
        usage = {
            "prompt_tokens": in_tok,
            "completion_tokens": out_tok,
            "total_tokens": in_tok + out_tok,
            "latencyMs": round(dt_ms, 1),
            "finishReason": data.get("stop_reason"),
        }
        return content, usage

    # OpenAI-compatible (OpenAI GPT, Gemini OpenAI-compat, DeepSeek, Doubao/Ark, GLM, etc.)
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
    with urllib.request.urlopen(req, timeout=150) as resp:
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
    cleaned = re.sub(r"^```[a-zA-Z0-9_-]*\s*\n", "", text.strip())
    return cleaned.strip() + "\n"


def extract_multi_files(text: str, expected_files: list[str]) -> dict[str, str]:
    """Parse `=== FILE: name ===` followed by a fenced code block for multi-file LLM responses."""
    files: dict[str, str] = {}
    pat = re.compile(
        r"(?:===\s*FILE:\s*([A-Za-z0-9_./-]+)\s*===|###\s*`?([A-Za-z0-9_./-]+)`?)\s*\n```[a-zA-Z0-9_-]*\s*\n(.*?)```",
        re.DOTALL,
    )
    for m in pat.finditer(text):
        fname = (m.group(1) or m.group(2) or "").strip().lstrip("./")
        base = Path(fname).name
        if base in expected_files:
            files[base] = m.group(3).strip() + "\n"
    # Fallback: match code blocks sequentially if exactly len(expected_files) blocks exist
    if len(files) < len(expected_files):
        blocks = [m.group(1).strip() + "\n" for m in re.finditer(r"```[a-zA-Z0-9_-]*\s*\n(.*?)```", text, re.DOTALL)]
        if len(blocks) >= len(expected_files):
            for fname, blk in zip(expected_files, blocks[-len(expected_files):]):
                files.setdefault(fname, blk)
    return files


def extract_json_block(text: str):
    for m in re.finditer(r"```json\s*\n(.*?)```", text, re.DOTALL | re.IGNORECASE):
        try:
            return json.loads(m.group(1).strip())
        except Exception:
            pass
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


def sanitize_text(s: str) -> str:
    s = re.sub(r"[A-Za-z]:[\\/][^\s\"']*?[Tt]emp[\\/][^\s\"']+", "<tmp>", s)
    s = re.sub(r"[A-Za-z]:[\\/][Uu]sers[\\/][^\s\"']+", "<local>", s)
    s = re.sub(r"/tmp/[^\s\"']+", "<tmp>", s)
    return s


def run_cmd(args, cwd, timeout=60, input_text=None):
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


def run_python_arm(task: dict, provider: str, base_url: str, api_key: str, model: str) -> dict:
    total_tokens = 0
    is_multi = bool(task.get("multifile"))
    if is_multi:
        exp_files = task["files_py"]
        sys_prompt = (
            "你是资深 Python 工程师。请编写严格带完整类型注解（全部文件均需通过 `mypy --strict`）并含 `pytest` 单元测试的多文件工程。\n"
            f"请严格按以下格式输出全部 {len(exp_files)} 个文件（文件名必须精确为 {', '.join(exp_files)}）：\n"
            + "\n".join(f"=== FILE: {fn} ===\n```python\n...\n```" for fn in exp_files)
            + "\n外部数据库和清算接口在测试中用内存 fake 模拟。"
        )
    else:
        exp_files = ["test_solution.py"]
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
    max_turns = 6 if is_multi else 4
    with tempfile.TemporaryDirectory() as td:
        d = Path(td)
        for turn in range(1, max_turns + 1):
            turns_used = turn
            reply, usage = call_llm(provider, base_url, api_key, model, messages)
            total_tokens += int(usage.get("total_tokens", 0))
            messages.append({"role": "assistant", "content": reply})

            if is_multi:
                parsed = extract_multi_files(reply, exp_files)
                missing = [fn for fn in exp_files if fn not in parsed]
                if missing:
                    last_err = f"missing files: {missing}"
                    messages.append({"role": "user", "content": f"缺少文件 {missing}，请使用 `=== FILE: <name> ===` 重新输出全部文件。"})
                    continue
                for fn, content in parsed.items():
                    (d / fn).write_text(content, encoding="utf-8")
            else:
                (d / "test_solution.py").write_text(extract_code_block(reply, ("python", "py")), encoding="utf-8")

            rc_m, out_m, err_m = run_cmd([sys.executable, "-m", "mypy", "--strict", *exp_files], d)
            if rc_m != 0:
                last_err = sanitize_text(f"mypy: {(out_m + err_m).strip()[:700]}")
                messages.append({"role": "user", "content": f"mypy --strict 失败，请修复并重新输出完整代码：\n{last_err}"})
                continue
            test_target = exp_files[-1]
            rc_t, out_t, err_t = run_cmd([sys.executable, "-m", "pytest", "-q", test_target], d)
            if rc_t != 0:
                last_err = sanitize_text(f"pytest: {(out_t + err_t).strip()[:700]}")
                messages.append({"role": "user", "content": f"pytest 失败，请修复并重新输出完整代码：\n{last_err}"})
                continue
            passed = True
            last_err = ""
            break
    return {
        "language": "Python 3.14 (mypy --strict + pytest)",
        "multifile": is_multi,
        "fileCount": len(exp_files),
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


def run_infal_v21_arm(
    task: dict,
    infal_exe: Path,
    primer_zh: str,
    provider: str,
    base_url: str,
    api_key: str,
    model: str,
) -> dict:
    total_tokens = 0
    mode = task["mode"]
    is_multi = bool(task.get("multifile"))
    exp_files = task["files_infal"] if is_multi else ["main.infal"]

    extra_rules = (
        "## 补充规范\n"
        "- 所有公开业务函数请加 `公开`；涉及退款、计费、风控或安全底线的核心纯函数请加 `关键规则`。\n"
        "- 如使用 `db.exec` 请在调用它的模块及入口均声明对应 `#底线：允许表 <表名>`（例如 `refunds` 或 `settlements`）；\n"
        "- 如使用 `net.post` 请声明对应 `#底线：允许域名 \"<域名>\"`（例如 `\"pay.example.invalid\"` 或 `\"settle.example.invalid\"`）；自主规划请声明 `#底线：最大步数 200000`。\n"
        "- 跨模块引入语法：`#引入 \"./pricing.infal\" 作为 定价`、`#引入 \"./ledger.infal\" 作为 账本`，调用方式 `定价.方法名(...)`、`账本.方法名(...)`。\n"
        "- 外部 I/O（`net.post` / `db.exec`）返回值带 `[UNTRUSTED]` 污点：在用于 `#如果`/`#断言` 分支判断前，请先在读取边界对状态码或文本字段做 `净化(...)` 或 `校验格式(...)`，避免触发 `TAINT_CONTROL_FLOW`。\n"
        "- 注意：`#模拟能力 \"store.set\", [\"STORED\"]`、`#模拟能力 \"db.exec\", [{\"changes\": 1}]`、`#模拟能力 \"net.post\", [{\"status\": 200}]` 写在 `#测试` 块内，按调用顺序提供模拟返回值列表。\n"
    )
    if is_multi:
        extra_rules += (
            f"- 请严格按以下格式输出全部 {len(exp_files)} 个文件（文件名必须精确为 {', '.join(exp_files)}）：\n"
            + "\n".join(f"=== FILE: {fn} ===\n```infal\n...\n```" for fn in exp_files)
            + "\n单元测试 `#测试` 请统一写在 `main.infal` 中。"
        )
    else:
        extra_rules += "- 请只输出一个完整可运行的 ```infal ... ``` 代码块（包含实现和覆盖边界值的 `#测试`/`#断言`）。"

    sys_prompt = f"{primer_zh}\n\n{extra_rules}"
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

        max_turns = 6 if is_multi else 4
        for turn in range(1, max_turns + 1):
            build_turns = turn
            reply, usage = call_llm(provider, base_url, api_key, model, messages)
            total_tokens += int(usage.get("total_tokens", 0))
            messages.append({"role": "assistant", "content": reply})

            if is_multi:
                parsed = extract_multi_files(reply, exp_files)
                missing = [fn for fn in exp_files if fn not in parsed]
                if missing:
                    last_err = f"missing files: {missing}"
                    messages.append({"role": "user", "content": f"缺少文件 {missing}，请使用 `=== FILE: <name> ===` 重新输出全部文件。"})
                    continue
                for fn, content in parsed.items():
                    (d / fn).write_text(content, encoding="utf-8")
            else:
                (d / "main.infal").write_text(extract_code_block(reply, ("infal", "pons")), encoding="utf-8")

            rc_c, out_c, err_c = run_cmd([str(infal_exe), "check", "main.infal", "--no-ai", "--json"], d)
            if rc_c != 0:
                last_err = sanitize_text(f"check: {(out_c + err_c).strip()[:1200]}")
                messages.append({"role": "user", "content": f"infal check 失败，请修复并重新输出完整代码：\n{last_err}"})
                continue
            compiled = True

            rc_t, out_t, err_t = run_cmd([str(infal_exe), "test", "main.infal", "--no-ai", "--json"], d)
            tj = parse_last_json(out_t) or {}
            if rc_t != 0 or tj.get("passed", 0) == 0 or tj.get("failed", 0) > 0:
                last_err = sanitize_text(f"test: {(out_t + err_t).strip()[:1200]}")
                messages.append({"role": "user", "content": f"infal test 失败，请修复并重新输出完整代码：\n{last_err}"})
                continue
            tests_passed = True
            last_err = ""

            rc_r, out_r, _ = run_cmd([str(infal_exe), "review", "main.infal", "--json"], d)
            rj = parse_last_json(out_r) or {}
            mutation_verdict = rj.get("progress", {}).get("testAdequacy", {}).get("verdict", "UNASSESSED")
            b_codes = [b.get("code") for b in rj.get("progress", {}).get("blockers", [])]
            if "WEAK_TEST_COVERAGE" in b_codes and turn < max_turns:
                samples = rj.get("progress", {}).get("testAdequacy", {}).get("survivingSamples", [])[:6]
                messages.append({
                    "role": "user",
                    "content": (
                        f"infal review 检出弱测试（{mutation_verdict}），逃逸变异体：{samples}。\n"
                        "请补充覆盖这些边界条件的 `#断言`，并重新输出完整代码。"
                    ),
                })
                continue
            break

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
            c_reply, c_usage = call_llm(provider, base_url, api_key, model, messages, max_tokens=2400)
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
        "language": f"Infal 0.57.1 V2.1 ({mode})",
        "mode": mode,
        "multifile": is_multi,
        "fileCount": len(exp_files),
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
    ap.add_argument("--provider", default="auto", choices=["auto", "openai", "anthropic", "gemini"])
    ap.add_argument("--model", default="")
    ap.add_argument("--base-url", default="")
    ap.add_argument("--tasks", default="", help="Optional comma-separated task IDs (e.g. T4_MULTIFILE_ORDER_SETTLEMENT)")
    args = ap.parse_args()
    infal_exe = Path(args.infal).resolve()

    model = (args.model or os.environ.get("INFAL_BENCH_MODEL") or "deepseek-chat").strip()
    raw_url = (args.base_url or os.environ.get("INFAL_BENCH_BASE_URL") or "").strip()
    provider = detect_provider(args.provider, raw_url, model)
    base_url = raw_url or default_base_url(provider)

    api_key = (
        os.environ.get("INFAL_BENCH_API_KEY")
        or (os.environ.get("ANTHROPIC_API_KEY") if provider == "anthropic" else "")
        or (os.environ.get("GEMINI_API_KEY") if provider == "gemini" else "")
        or os.environ.get("DEEPSEEK_API_KEY")
        or os.environ.get("OPENAI_API_KEY")
        or ""
    ).strip()
    if not api_key:
        raise SystemExit(
            "Missing API key env var (set INFAL_BENCH_API_KEY, ANTHROPIC_API_KEY, OPENAI_API_KEY, GEMINI_API_KEY, or DEEPSEEK_API_KEY)."
        )

    selected = TASKS
    if args.tasks.strip():
        want = {t.strip() for t in args.tasks.split(",") if t.strip()}
        selected = [t for t in TASKS if t["id"] in want]
        assert selected, f"No matching tasks for {want}"

    rc_p, primer_zh, _ = run_cmd([str(infal_exe), "primer", "--core", "--lang", "zh"], Path.cwd())
    assert rc_p == 0 and len(primer_zh) > 200, "Failed to load Infal ZH primer"

    records = []
    for task in selected:
        print(f"\n=== [{task['id']}] ({task['mode']}, multi={task['multifile']}) {task['title']} ===", flush=True)
        py_res = run_python_arm(task, provider, base_url, api_key, model)
        print(
            f"  Python 3.14 : pass={py_res['passedToolchain']} turns={py_res['turns']} "
            f"tokens={py_res['totalTokens']} surfaced=0 blockedOnL2=False",
            flush=True,
        )
        inf_res = run_infal_v21_arm(task, infal_exe, primer_zh, provider, base_url, api_key, model)
        print(
            f"  Infal 0.57.1: compiled={inf_res['compiled']} tests={inf_res['testsPassed']} "
            f"buildTurns={inf_res['buildTurns']} mutation={inf_res['mutationAdequacy']} "
            f"risk={inf_res['riskProfileCounts']} clues={inf_res['compilerCluesBeforeClarify']}->{inf_res['compilerCluesAfterClarify']} "
            f"proposed={inf_res['hostLlmProposedAssumptions']} (L2={inf_res['pendingL2Count']}, L1={inf_res['l1AssumedCount']}, L0={inf_res['l0SilentCount']}) "
            f"clarifyBlocked={inf_res['clarificationBlocked']} blockers={inf_res['blockerCodes']}",
            flush=True,
        )
        records.append({
            "taskId": task["id"],
            "mode": task["mode"],
            "multifile": task["multifile"],
            "title": task["title"],
            "python": py_res,
            "infal": inf_res,
        })

    payload = {
        "pillar": "Pillar 3: Live External LLM Blind Clarification & Governance Benchmark",
        "provider": provider,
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
