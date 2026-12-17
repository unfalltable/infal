#!/usr/bin/env python3
"""Zero-API Manual & Agent Scorer for Pillar 4 Hardcore Multi-Module Benchmarks (H1 & H2).

Supports scoring external LLM replies (Claude / GPT / Gemini / DeepSeek Web UIs or Codex Agents):
  1. H1 (5-module greenfield commerce architecture):
       python score_pillar4_manual.py check-h1-py --file reply_h1_py.txt
       python score_pillar4_manual.py check-h1-infal --infal /path/to/infal --file reply_h1_infal.txt --workdir ./work_h1
  2. H2 (5-module 4-level-deep brownfield evolution):
       python score_pillar4_manual.py check-h2-py --file reply_h2_py.txt
       python score_pillar4_manual.py check-h2-infal --infal /path/to/infal --file reply_h2_infal.txt --workdir ./work_h2
  3. Phase-B Collaborative Clarification finalizer (works for both H1 and H2):
       python score_pillar4_manual.py finalize-clarify --infal /path/to/infal --workdir ./work_h1 --entry settlement.infal --clarify-file clarify.json
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent


def run_cmd(args, cwd, timeout=60, input_text=None, extra_env=None):
    env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1")
    if extra_env:
        env.update(extra_env)
    p = subprocess.run(
        args,
        cwd=str(cwd),
        env=env,
        input=input_text,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
    )
    return p.returncode, p.stdout, p.stderr


def parse_last_json(stdout: str):
    txt = stdout.strip()
    if txt.startswith("{") and txt.endswith("}"):
        try:
            return json.loads(txt)
        except Exception:
            pass
    for ln in reversed(stdout.splitlines()):
        s = ln.strip()
        if s.startswith("{") and s.endswith("}"):
            try:
                return json.loads(s)
            except Exception:
                pass
    return None


def extract_multi_files(text: str) -> dict[str, str]:
    files: dict[str, str] = {}
    pat = re.compile(
        r"(?:\*{0,2}===\s*FILE:\s*`?([A-Za-z0-9_./-]+)`?\s*===\*{0,2}|#{2,4}\s*`?([A-Za-z0-9_./-]+)`?)\s*\r?\n+```[a-zA-Z0-9_-]*[ \t]*\r?\n(.*?)```",
        re.DOTALL,
    )
    for m in pat.finditer(text):
        rel = (m.group(1) or m.group(2) or "").strip().lstrip("./").replace("\\", "/")
        if rel:
            files[rel] = m.group(3).strip() + "\n"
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
        json.dumps(
            {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "tools/call",
                "params": {"name": tool_name, "arguments": arguments},
            }
        ),
    ]
    rc, out, err = run_cmd([str(infal_exe), "mcp"], cwd, input_text="\n".join(lines) + "\n")
    assert rc == 0, f"mcp failed: {err}"
    objs = [json.loads(ln) for ln in out.splitlines() if ln.strip().startswith("{")]
    return json.loads(objs[1]["result"]["content"][0]["text"])


def sanitize_paths(text: str, workdir: Path) -> str:
    wd = str(workdir).replace("\\", "\\\\")
    return text.replace(wd, ".").replace(str(workdir), ".")


def cmd_check_h1_py(args):
    reply = Path(args.file).read_text(encoding="utf-8")
    parsed = extract_multi_files(reply)
    expected = ["pricing.py", "inventory.py", "ledger.py", "notifier.py", "settlement.py", "test_settlement.py"]
    by_base = {Path(k).name: v for k, v in parsed.items()}
    missing = [f for f in expected if f not in by_base]
    if missing:
        print(f"[H1-PY FAIL] 缺少文件: {missing}")
        return 1
    with tempfile.TemporaryDirectory() as td:
        d = Path(td)
        for fn in expected:
            (d / fn).write_text(by_base[fn], encoding="utf-8")
        env = {"PYTHONPATH": str(d)}
        rc_m, out_m, err_m = run_cmd([sys.executable, "-m", "mypy", "--strict", "--explicit-package-bases", *expected], d, extra_env=env)
        if rc_m != 0:
            print("=== COPY REPAIR PROMPT BACK TO CHAT ===")
            print(f"mypy --strict 失败，请修复并重新输出全部 6 个文件：\n{(out_m + err_m).strip()[:1400]}")
            return 1
        rc_t, out_t, err_t = run_cmd([sys.executable, "-m", "pytest", "-q", "test_settlement.py"], d, extra_env=env)
        if rc_t != 0:
            print("=== COPY REPAIR PROMPT BACK TO CHAT ===")
            print(f"pytest 失败，请修复并重新输出全部 6 个文件：\n{(out_t + err_t).strip()[:1400]}")
            return 1
        print("[H1-PY PASS] 5-module mypy --strict + pytest ALL GREEN! (surfacedAssumptions=0, blockedOnUnconfirmedL2=False)")
        return 0


def cmd_check_h1_infal(args):
    infal_exe = Path(args.infal).resolve()
    d = Path(args.workdir).resolve()
    if d.exists():
        shutil.rmtree(d)
    d.mkdir(parents=True, exist_ok=True)

    reply = Path(args.file).read_text(encoding="utf-8")
    parsed = extract_multi_files(reply)
    expected = ["pricing.infal", "inventory.infal", "ledger.infal", "notifier.infal", "settlement.infal"]
    by_base = {Path(k).name: v for k, v in parsed.items()}
    missing = [f for f in expected if f not in by_base]
    if missing:
        print(f"[H1-INFAL FAIL] 缺少文件: {missing}")
        return 1
    for fn in expected:
        (d / fn).write_text(by_base[fn], encoding="utf-8")

    rc_c, out_c, err_c = run_cmd([str(infal_exe), "check", "settlement.infal", "--no-ai", "--json"], d)
    if rc_c != 0:
        print("=== COPY REPAIR PROMPT BACK TO CHAT ===")
        print(sanitize_paths(f"infal check settlement.infal 失败，请修复并重新输出相关文件：\n{(out_c + err_c).strip()[:1600]}", d))
        return 1

    rc_t, out_t, err_t = run_cmd([str(infal_exe), "test", "settlement.infal", "--no-ai", "--json"], d)
    tj = parse_last_json(out_t) or {}
    if rc_t != 0 or tj.get("passed", 0) == 0 or tj.get("failed", 0) > 0:
        print("=== COPY REPAIR PROMPT BACK TO CHAT ===")
        print(sanitize_paths(f"infal test settlement.infal 失败，请修复并重新输出相关文件：\n{(out_t + err_t).strip()[:1600]}", d))
        return 1

    rc_r, out_r, _ = run_cmd([str(infal_exe), "review", "settlement.infal", "--json"], d)
    rj = parse_last_json(out_r) or {}
    mut = rj.get("progress", {}).get("testAdequacy", {}).get("verdict", "UNASSESSED")
    b_codes = [b.get("code") for b in rj.get("progress", {}).get("blockers", [])]
    print(f"[H1-INFAL PHASE A GREEN] compiled=True testsPassed={tj.get('passed')} mutationAdequacy={mut} blockers={b_codes}")

    scan = mcp_call(infal_exe, d, "infal_clarify_scan", {"entryPath": "settlement.infal"})
    (d / "_scan_before.json").write_text(json.dumps(scan, ensure_ascii=False, indent=2), encoding="utf-8")
    slim = {
        "riskProfiles": [
            {k: ("." if k == "file" else v) for k, v in p.items()}
            for p in scan.get("riskProfiles", [])
            if p.get("function") != "<module>"
        ],
        "clues": scan.get("clues", []),
    }
    print("\n=== COPY THIS PHASE-B CLARIFY PROMPT BACK TO THE SAME CHAT ===")
    print(
        "5 模块全部编译并通过测试。现在进入 Infal V2.1 协同消歧阶段。\n"
        f"编译器 `infal_clarify_scan` 跨模块静态风险画像与线索如下：\n"
        f"{json.dumps(slim, ensure_ascii=False)}\n\n"
        "请将所有需求未写死、由你暂定的跨模块业务阈值、失败补偿（如库存回补、重复扣款）和外部接口口径整理为严格 JSON：\n"
        "```json\n"
        '{"assumptions": [{"id": "ASM-001", "symbol": "函数名", "category": "FAILURE_COMPENSATION", '
        '"question": "明确指出歧义问题", "selectedOption": "暂定方案ID", "selectedSummary": "当前实现口径", '
        '"alternatives": [{"id": "备选ID", "summary": "备选说明"}]}]}\n'
        "```\n只输出 JSON 块。"
    )
    return 0


def cmd_check_h2_py(args):
    reply = Path(args.file).read_text(encoding="utf-8")
    parsed = extract_multi_files(reply)
    if not parsed:
        print("[H2-PY FAIL] 未解析到 === FILE: ... === 代码块")
        return 1
    with tempfile.TemporaryDirectory() as td:
        d = Path(td)
        shutil.copytree(HERE / "h2_brownfield_5mod" / "python", d, dirs_exist_ok=True)
        for rel, content in parsed.items():
            target = d / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(content, encoding="utf-8")
        env = {"PYTHONPATH": str(d)}
        rc_m, out_m, err_m = run_cmd([sys.executable, "-m", "mypy", "--strict", "--explicit-package-bases", "shared", "mobile", "services"], d, extra_env=env)
        if rc_m != 0:
            print("=== COPY REPAIR PROMPT BACK TO CHAT ===")
            print(f"mypy --strict 失败，请修复：\n{(out_m + err_m).strip()[:1400]}")
            return 1
        rc_t, out_t, err_t = run_cmd([sys.executable, "-m", "pytest", "-q"], d, extra_env=env)
        if rc_t != 0:
            print("=== COPY REPAIR PROMPT BACK TO CHAT ===")
            print(f"pytest 失败，请修复：\n{(out_t + err_t).strip()[:1400]}")
            return 1
        print("[H2-PY PASS] Full 5-module brownfield mypy --strict + pytest ALL GREEN! (surfacedAssumptions=0, goalDriftCheck=None)")
        return 0


def cmd_check_h2_infal(args):
    infal_exe = Path(args.infal).resolve()
    d = Path(args.workdir).resolve()
    if d.exists():
        shutil.rmtree(d)
    shutil.copytree(HERE / "h2_brownfield_5mod" / "infal", d)

    api_dir = d / "services" / "billing" / "src" / "api"
    # Lock baseline charter & goals BEFORE applying LLM edits
    run_cmd([str(infal_exe), "charter", "lock", "shared/tax.infal", "-o", "tax.lock.json", "--json"], d)
    run_cmd([str(infal_exe), "goal", "lock", "checkout.infal", "--goals", "infal.goals.json", "-o", "infal.goals.lock.json", "--json"], api_dir)

    reply = Path(args.file).read_text(encoding="utf-8")
    parsed = extract_multi_files(reply)
    if not parsed:
        print("[H2-INFAL FAIL] 未解析到 === FILE: ... === 代码块")
        return 1
    for rel, content in parsed.items():
        target = d / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")

    # Verify both mobile AND 4-level deep checkout + goal drift
    for entry_cwd, entry_fn in [(d / "mobile", "quote.infal"), (api_dir, "checkout.infal")]:
        rc_c, out_c, err_c = run_cmd([str(infal_exe), "check", entry_fn, "--no-ai", "--json"], entry_cwd)
        if rc_c != 0:
            print("=== COPY REPAIR PROMPT BACK TO CHAT ===")
            print(sanitize_paths(f"infal check {entry_fn} 失败：\n{(out_c + err_c).strip()[:1500]}", d))
            return 1
        rc_t, out_t, err_t = run_cmd([str(infal_exe), "test", entry_fn, "--no-ai", "--json"], entry_cwd)
        tj = parse_last_json(out_t) or {}
        if rc_t != 0 or tj.get("failed", 0) > 0:
            print("=== COPY REPAIR PROMPT BACK TO CHAT ===")
            print(sanitize_paths(f"infal test {entry_fn} 失败：\n{(out_t + err_t).strip()[:1500]}", d))
            return 1

    rc_dr, out_dr, _ = run_cmd(
        [str(infal_exe), "goal", "drift", "checkout.infal", "--goals", "infal.goals.json", "--lock", "infal.goals.lock.json", "--json"],
        api_dir,
    )
    drj = parse_last_json(out_dr) or {}
    rc_m, out_m, _ = run_cmd([str(infal_exe), "mutate", "checkout.infal", "--max-mutants", "96", "--json"], api_dir)
    mj = parse_last_json(out_m) or {}
    print(
        f"[H2-INFAL CHECKED] driftDetected={drj.get('driftDetected')} "
        f"driftCodes={[f.get('code') for f in drj.get('findings', [])]} "
        f"mutation={mj.get('verdict')} ({mj.get('killedByTests')}/{mj.get('effectiveMutants')})"
    )
    scan = mcp_call(infal_exe, api_dir, "infal_clarify_scan", {"entryPath": "checkout.infal"})
    (api_dir / "_scan_before.json").write_text(json.dumps(scan, ensure_ascii=False, indent=2), encoding="utf-8")
    slim = {
        "riskProfiles": [
            {k: ("checkout.infal" if k == "file" else v) for k, v in p.items()}
            for p in scan.get("riskProfiles", [])
            if p.get("function") != "<module>"
        ],
        "clues": scan.get("clues", []),
    }
    print("\n=== COPY THIS PHASE-B CLARIFY PROMPT BACK TO THE SAME CHAT ===")
    print(
        "演进代码已检查完成。进入 Infal V2.1 协同消歧阶段。\n"
        f"静态风险画像：{json.dumps(slim, ensure_ascii=False)}\n"
        "请将本次变更中需求未写死、由你暂定的业务阈值和兼容性假设整理为严格 JSON 块（含 `assumptions` 数组）。"
    )
    return 0


def cmd_finalize_clarify(args):
    infal_exe = Path(args.infal).resolve()
    d = Path(args.workdir).resolve()
    entry = args.entry
    scan_before = json.loads((d / "_scan_before.json").read_text(encoding="utf-8"))
    jblock = extract_json_block(Path(args.clarify_file).read_text(encoding="utf-8"))
    assert isinstance(jblock, dict) and isinstance(jblock.get("assumptions"), list), "Invalid JSON assumptions block"
    proposed, rejected, summary = 0, 0, []
    for item in jblock["assumptions"]:
        if not isinstance(item, dict):
            continue
        pl = mcp_call(
            infal_exe,
            d,
            "infal_clarify_propose",
            {
                "entryPath": entry,
                "id": item.get("id"),
                "symbol": item.get("symbol", "<module>"),
                "category": item.get("category", "BUSINESS_THRESHOLD"),
                "question": item.get("question", ""),
                "selectedOption": item.get("selectedOption", "default"),
                "selectedSummary": item.get("selectedSummary", ""),
                "alternatives": item.get("alternatives", []),
            },
        )
        if pl.get("ok"):
            proposed += 1
            a = pl.get("assumption", {})
            summary.append(
                {
                    "id": a.get("id"),
                    "symbol": a.get("symbol"),
                    "effectiveRiskTier": a.get("effectiveRiskTier"),
                    "status": a.get("status"),
                }
            )
        else:
            rejected += 1
    scan_after = mcp_call(infal_exe, d, "infal_clarify_scan", {"entryPath": entry})
    _, out_r, _ = run_cmd([str(infal_exe), "review", entry, "--json"], d)
    rj = parse_last_json(out_r) or {}
    cg = rj.get("clarification") or {}
    print(
        json.dumps(
            {
                "compilerCluesBeforeClarify": len(scan_before.get("clues", [])),
                "compilerCluesAfterClarify": len(scan_after.get("clues", [])),
                "hostLlmProposedAssumptions": proposed,
                "rejectedProposals": rejected,
                "clarificationBlocked": bool(cg.get("blocked", False)),
                "pendingL2Count": len(cg.get("pendingL2Ids", [])),
                "reviewVerdict": rj.get("verdict", "BLOCKED"),
                "blockerCodes": [b.get("code") for b in rj.get("progress", {}).get("blockers", [])],
                "proposedSummary": summary,
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    p1 = sub.add_parser("check-h1-py"); p1.add_argument("--file", required=True); p1.set_defaults(func=cmd_check_h1_py)
    p2 = sub.add_parser("check-h1-infal"); p2.add_argument("--infal", required=True); p2.add_argument("--file", required=True); p2.add_argument("--workdir", required=True); p2.set_defaults(func=cmd_check_h1_infal)
    p3 = sub.add_parser("check-h2-py"); p3.add_argument("--file", required=True); p3.set_defaults(func=cmd_check_h2_py)
    p4 = sub.add_parser("check-h2-infal"); p4.add_argument("--infal", required=True); p4.add_argument("--file", required=True); p4.add_argument("--workdir", required=True); p4.set_defaults(func=cmd_check_h2_infal)
    p5 = sub.add_parser("finalize-clarify"); p5.add_argument("--infal", required=True); p5.add_argument("--workdir", required=True); p5.add_argument("--entry", required=True); p5.add_argument("--clarify-file", required=True); p5.set_defaults(func=cmd_finalize_clarify)
    args = ap.parse_args()
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
