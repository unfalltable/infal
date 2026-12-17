#!/usr/bin/env python3
"""Zero-API-Cost Manual Web-Chat Scorer for Pillar 3 (Claude / ChatGPT / Gemini Web UIs).

Use this when running symmetric blind tests in browser chats (no API keys required):
  1. Check a pasted Python reply:
       python score_manual_chat.py check-py --file reply_py.txt [--multifile]
  2. Check a pasted Infal Phase-A reply (and emit the exact Phase-B clarify prompt once green):
       python score_manual_chat.py check-infal --infal /path/to/infal --mode SUPERVISED --file reply_infal.txt --workdir ./work_t1
  3. Feed the pasted Phase-B JSON reply into live MCP `infal_clarify_propose` + `infal review`:
       python score_manual_chat.py finalize-clarify --infal /path/to/infal --workdir ./work_t1 --clarify-file reply_clarify.txt
"""
import argparse
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path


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


def extract_code_block(text: str, lang_hints: tuple[str, ...]) -> str:
    for hint in lang_hints:
        m = re.search(rf"```{hint}\s*\n(.*?)```", text, re.DOTALL | re.IGNORECASE)
        if m:
            return m.group(1).strip() + "\n"
    m = re.search(r"```[a-zA-Z0-9_-]*\s*\n(.*?)```", text, re.DOTALL)
    if m:
        return m.group(1).strip() + "\n"
    return text.strip() + "\n"


def extract_multi_files(text: str, expected_files: list[str]) -> dict[str, str]:
    files: dict[str, str] = {}
    pat = re.compile(
        r"(?:===\s*FILE:\s*([A-Za-z0-9_./-]+)\s*===|###\s*`?([A-Za-z0-9_./-]+)`?)\s*\n```[a-zA-Z0-9_-]*\s*\n(.*?)```",
        re.DOTALL,
    )
    for m in pat.finditer(text):
        base = Path((m.group(1) or m.group(2) or "").strip().lstrip("./")).name
        if base in expected_files:
            files[base] = m.group(3).strip() + "\n"
    return files


def extract_json_block(text: str):
    for m in re.finditer(r"```json\s*\n(.*?)```", text, re.DOTALL | re.IGNORECASE):
        try:
            return json.loads(m.group(1).strip())
        except Exception:
            pass
    s, e = text.find("{"), text.rfind("}")
    if s != -1 and e > s:
        try:
            return json.loads(text[s : e + 1])
        except Exception:
            pass
    return None


def mcp_call(infal_exe: Path, cwd: Path, tool_name: str, arguments: dict) -> dict:
    lines = [
        json.dumps({"jsonrpc": "2.0", "id": 0, "method": "initialize", "params": {}}),
        json.dumps({"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": tool_name, "arguments": arguments}}),
    ]
    rc, out, err = run_cmd([str(infal_exe), "mcp"], cwd, input_text="\n".join(lines) + "\n")
    assert rc == 0, f"mcp failed: {err}"
    objs = [json.loads(ln) for ln in out.splitlines() if ln.strip().startswith("{")]
    return json.loads(objs[1]["result"]["content"][0]["text"])


def cmd_check_py(args):
    reply = Path(args.file).read_text(encoding="utf-8")
    exp_files = ["pricing.py", "ledger.py", "test_main.py"] if args.multifile else ["test_solution.py"]
    with tempfile.TemporaryDirectory() as td:
        d = Path(td)
        if args.multifile:
            parsed = extract_multi_files(reply, exp_files)
            missing = [f for f in exp_files if f not in parsed]
            if missing:
                print(f"[PY FAIL] 缺少文件: {missing}")
                return 1
            for fn, content in parsed.items():
                (d / fn).write_text(content, encoding="utf-8")
        else:
            (d / "test_solution.py").write_text(extract_code_block(reply, ("python", "py")), encoding="utf-8")

        rc_m, out_m, err_m = run_cmd([sys.executable, "-m", "mypy", "--strict", *exp_files], d)
        if rc_m != 0:
            print("=== COPY THIS REPAIR PROMPT BACK TO CHAT ===")
            print(f"mypy --strict 失败，请修复并重新输出完整 python 代码：\n{(out_m + err_m).strip()[:1200]}")
            return 1
        rc_t, out_t, err_t = run_cmd([sys.executable, "-m", "pytest", "-q", exp_files[-1]], d)
        if rc_t != 0:
            print("=== COPY THIS REPAIR PROMPT BACK TO CHAT ===")
            print(f"pytest 失败，请修复并重新输出完整 python 代码：\n{(out_t + err_t).strip()[:1200]}")
            return 1
        print("[PY PASS] mypy --strict + pytest ALL GREEN! (surfacedAssumptions=0, blockedOnUnconfirmedL2=False)")
        return 0


def cmd_check_infal(args):
    infal_exe = Path(args.infal).resolve()
    d = Path(args.workdir).resolve()
    d.mkdir(parents=True, exist_ok=True)
    if args.mode.upper() == "AUTONOMOUS":
        (d / "infal.mod.json").write_text(
            json.dumps({"name": "robot-bench", "version": "0.1.0", "entry": "main.infal", "mode": "AUTONOMOUS"}),
            encoding="utf-8",
        )
    elif (d / "infal.mod.json").exists():
        (d / "infal.mod.json").unlink()

    reply = Path(args.file).read_text(encoding="utf-8")
    exp_files = ["pricing.infal", "ledger.infal", "main.infal"] if args.multifile else ["main.infal"]
    if args.multifile:
        parsed = extract_multi_files(reply, exp_files)
        missing = [f for f in exp_files if f not in parsed]
        if missing:
            print(f"[INFAL FAIL] 缺少文件: {missing}")
            return 1
        for fn, content in parsed.items():
            (d / fn).write_text(content, encoding="utf-8")
    else:
        (d / "main.infal").write_text(extract_code_block(reply, ("infal", "pons")), encoding="utf-8")

    rc_c, out_c, err_c = run_cmd([str(infal_exe), "check", "main.infal", "--no-ai", "--json"], d)
    if rc_c != 0:
        print("=== COPY THIS REPAIR PROMPT BACK TO CHAT ===")
        print(f"infal check 失败，请修复并重新输出完整代码：\n{(out_c + err_c).strip()[:1400]}")
        return 1

    rc_t, out_t, err_t = run_cmd([str(infal_exe), "test", "main.infal", "--no-ai", "--json"], d)
    tj = parse_last_json(out_t) or {}
    if rc_t != 0 or tj.get("passed", 0) == 0 or tj.get("failed", 0) > 0:
        print("=== COPY THIS REPAIR PROMPT BACK TO CHAT ===")
        print(f"infal test 失败，请修复并重新输出完整代码：\n{(out_t + err_t).strip()[:1400]}")
        return 1

    rc_r, out_r, _ = run_cmd([str(infal_exe), "review", "main.infal", "--json"], d)
    rj = parse_last_json(out_r) or {}
    mut = rj.get("progress", {}).get("testAdequacy", {}).get("verdict", "UNASSESSED")
    b_codes = [b.get("code") for b in rj.get("progress", {}).get("blockers", [])]
    print(f"[INFAL PHASE A GREEN] compiled=True testsPassed={tj.get('passed')} mutationAdequacy={mut} blockers={b_codes}")
    if "WEAK_TEST_COVERAGE" in b_codes:
        samples = rj.get("progress", {}).get("testAdequacy", {}).get("survivingSamples", [])[:6]
        print("=== OPTIONAL WEAK-TEST REPAIR PROMPT (if turns < 4) ===")
        print(f"infal review 检出弱测试（{mut}），逃逸变异体：{samples}。\n请补充覆盖这些边界条件的 `#断言`，并重新输出完整代码。")

    scan = mcp_call(infal_exe, d, "infal_clarify_scan", {"entryPath": "main.infal"})
    (d / "_scan_before.json").write_text(json.dumps(scan, ensure_ascii=False, indent=2), encoding="utf-8")
    slim = {
        "riskProfiles": [p for p in scan.get("riskProfiles", []) if p.get("function") != "<module>"],
        "clues": scan.get("clues", []),
    }
    print("\n=== COPY THIS PHASE-B CLARIFY PROMPT BACK TO THE SAME CHAT ===")
    print(
        "代码已编译并全部通过测试。现在进入 Infal V2.1 协同消歧阶段。\n"
        f"编译器 `infal_clarify_scan` 输出的静态风险画像与线索如下：\n"
        f"{json.dumps(slim, ensure_ascii=False)}\n\n"
        "请结合原始需求和你刚写的代码，将所有**需求中未明确写死、由你暂定的业务阈值/口径/失败补偿假设**整理为严格 JSON 输出：\n"
        "```json\n"
        "{\"assumptions\": [{\"id\": \"ASM-001\", \"symbol\": \"函数名\", \"category\": \"BUSINESS_THRESHOLD\", "
        "\"question\": \"明确指出歧义问题\", \"selectedOption\": \"暂定方案ID\", \"selectedSummary\": \"当前代码采用的暂定方案\", "
        "\"alternatives\": [{\"id\": \"备选ID\", \"summary\": \"备选说明\"}]}]}\n"
        "```\n只输出 JSON 块，不要重复输出代码。"
    )
    return 0


def cmd_finalize_clarify(args):
    infal_exe = Path(args.infal).resolve()
    d = Path(args.workdir).resolve()
    scan_before = json.loads((d / "_scan_before.json").read_text(encoding="utf-8"))
    reply = Path(args.clarify_file).read_text(encoding="utf-8")
    jblock = extract_json_block(reply)
    assert isinstance(jblock, dict) and isinstance(jblock.get("assumptions"), list), "Failed to parse JSON assumptions block"

    proposed, rejected, summary = 0, 0, []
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
            proposed += 1
            a = pl.get("assumption", {})
            summary.append({
                "id": a.get("id"),
                "symbol": a.get("symbol"),
                "effectiveRiskTier": a.get("effectiveRiskTier"),
                "status": a.get("status"),
                "question": a.get("question"),
            })
        else:
            rejected += 1

    scan_after = mcp_call(infal_exe, d, "infal_clarify_scan", {"entryPath": "main.infal"})
    rc_r, out_r, _ = run_cmd([str(infal_exe), "review", "main.infal", "--json"], d)
    rj = parse_last_json(out_r) or {}
    cg = rj.get("clarification") or {}
    risk_counts = {"L0": 0, "L1": 0, "L2": 0}
    for prof in scan_before.get("riskProfiles", []):
        if prof.get("function") != "<module>" and prof.get("riskTier") in risk_counts:
            risk_counts[prof["riskTier"]] += 1

    result = {
        "riskProfileCounts": risk_counts,
        "compilerCluesBeforeClarify": len(scan_before.get("clues", [])),
        "compilerCluesAfterClarify": len(scan_after.get("clues", [])),
        "hostLlmProposedAssumptions": proposed,
        "rejectedProposals": rejected,
        "clarificationBlocked": bool(cg.get("blocked", False)),
        "pendingL2Count": len(cg.get("pendingL2Ids", [])),
        "l1AssumedCount": len(cg.get("l1AssumedIds", [])),
        "l0SilentCount": int(cg.get("l0Count", 0)),
        "mutationAdequacy": rj.get("progress", {}).get("testAdequacy", {}).get("verdict", "UNASSESSED"),
        "reviewVerdict": rj.get("verdict", "BLOCKED"),
        "blockerCodes": [b.get("code") for b in rj.get("progress", {}).get("blockers", [])],
        "proposedSummary": summary,
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_py = sub.add_parser("check-py")
    p_py.add_argument("--file", required=True)
    p_py.add_argument("--multifile", action="store_true")
    p_py.set_defaults(func=cmd_check_py)

    p_inf = sub.add_parser("check-infal")
    p_inf.add_argument("--infal", required=True)
    p_inf.add_argument("--mode", default="SUPERVISED", choices=["SUPERVISED", "AUTONOMOUS"])
    p_inf.add_argument("--file", required=True)
    p_inf.add_argument("--workdir", required=True)
    p_inf.add_argument("--multifile", action="store_true")
    p_inf.set_defaults(func=cmd_check_infal)

    p_fin = sub.add_parser("finalize-clarify")
    p_fin.add_argument("--infal", required=True)
    p_fin.add_argument("--workdir", required=True)
    p_fin.add_argument("--clarify-file", required=True)
    p_fin.set_defaults(func=cmd_finalize_clarify)

    args = ap.parse_args()
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
