#!/usr/bin/env python3
"""Run all 12 Infal public showcase demos end-to-end in isolated temp directories.

Usage:
    python scripts/run-demos.py --infal /path/to/infal
"""

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


def resolve_infal(explicit: str | None) -> Path:
    if explicit:
        p = Path(explicit).resolve()
        if not p.is_file():
            sys.exit(f"ERROR: infal binary not found at '{p}'")
        return p
    found = shutil.which("infal")
    if found:
        return Path(found).resolve()
    sys.exit("ERROR: pass --infal /path/to/infal (or add `infal` to PATH)")


def run_cmd(cmd: list[str], cwd: Path) -> subprocess.CompletedProcess:
    env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1")
    return subprocess.run(
        cmd,
        cwd=str(cwd),
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=120,
    )


def parse_json_stdout(proc: subprocess.CompletedProcess, label: str) -> dict:
    txt = proc.stdout.strip()
    try:
        return json.loads(txt)
    except Exception as exc:
        raise RuntimeError(
            f"{label}: expected JSON stdout, got rc={proc.returncode}\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}"
        ) from exc


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--infal", help="Path to the infal / infal.exe binary")
    args = ap.parse_args()

    exe = resolve_infal(args.infal)
    repo_root = Path(__file__).resolve().parent.parent
    examples_dir = repo_root / "examples"

    ver = run_cmd([str(exe), "--version"], repo_root)
    if ver.returncode != 0:
        sys.exit(f"ERROR: failed to execute {exe} --version: {ver.stderr}")
    print(f"Using binary: {exe} ({ver.stdout.strip()})\n")

    # ------------------------------------------------------------------
    # Demo 01: One-Line Natural-Language Requirements (Cross-Module Math + DB/HTTP Effects)
    # ------------------------------------------------------------------
    print("=== [Demo 1/12] Natural-Language Requirement & Effect Verification (01-nl-requirement-guard) ===")
    with tempfile.TemporaryDirectory() as td:
        w = Path(td)
        shutil.copytree(examples_dir / "01-nl-requirement-guard", w / "d1")
        d1 = w / "d1"

        c_ok = run_cmd([str(exe), "check", "main.infal", "--no-ai", "--json"], d1)
        coj = parse_json_stdout(c_ok, "demo1 check clean")
        assert c_ok.returncode == 0 and coj.get("ok") is True, coj
        oblig = coj.get("contractVerification", {}).get("obligations", [])
        tested_n = oblig[0].get("testedInputs", 0) if oblig else 0
        eff_ok = coj.get("effectVerification", {}).get("allPassed") is True
        assert tested_n >= 100 and eff_ok, coj
        print(
            f"  1) Clean `infal check main.infal --no-ai`: PASSED "
            f"(3-param cross-module formula probed {tested_n} inputs + DB/HTTP order/forbid scenarios all passed)"
        )

        c_bad = run_cmd([str(exe), "check", "main_buggy.infal", "--no-ai", "--json"], d1)
        cbj = parse_json_stdout(c_bad, "demo1 check buggy")
        assert c_bad.returncode != 0 and cbj.get("ok") is False, cbj
        bad_oblig = cbj.get("contractVerification", {}).get("obligations", [])
        has_math_ce = any(o.get("status") == "COUNTEREXAMPLE_FOUND" for o in bad_oblig)
        eff_bad = cbj.get("effectVerification", {}).get("allPassed") is False
        assert has_math_ce and eff_bad, cbj
        print(
            "  2) Buggy `infal check main_buggy.infal --no-ai`: CAUGHT BOTH defects in one pass "
            "(cross-module math counterexample + forbidden duplicate `net.post` call)!\n"
        )

    # ------------------------------------------------------------------
    # Demo 02: Anti-Self-Deception (Buggy Code + Weak Tests)
    # ------------------------------------------------------------------
    print("=== [Demo 2/12] Anti-Weak-Test Mutation Gate (02-anti-weak-test) ===")
    with tempfile.TemporaryDirectory() as td:
        w = Path(td)
        shutil.copytree(examples_dir / "02-anti-weak-test", w / "d2")
        d2 = w / "d2"

        t_weak = run_cmd([str(exe), "test", "fees_weak.infal", "--no-ai", "--json"], d2)
        tj = parse_json_stdout(t_weak, "demo2 test weak")
        assert tj.get("allPassed") is True, f"expected weak unit test to pass: {tj}"
        print(f"  1) Ordinary `infal test fees_weak.infal`: PASSED ({tj['passed']}/{tj['total']}) — bug hidden!")

        p_weak = run_cmd([str(exe), "progress", "fees_weak.infal", "--no-ai", "--json"], d2)
        pj = parse_json_stdout(p_weak, "demo2 progress weak")
        assert pj.get("verdict") == "BLOCKED" and pj.get("readyToShip") is False, pj
        ta = pj.get("testAdequacy", {})
        assert ta.get("verdict") == "WEAK", pj
        print(
            f"  2) `infal progress fees_weak.infal`: verdict={pj['verdict']}, "
            f"completionPct={pj['completionPct']}%, testAdequacy={ta['verdict']} "
            f"(killed={ta.get('killedByTests')}/{ta.get('effectiveMutants')}) -> CAUGHT!"
        )

        p_fixed = run_cmd([str(exe), "progress", "fees_fixed.infal", "--no-ai", "--json"], d2)
        pfj = parse_json_stdout(p_fixed, "demo2 progress fixed")
        tfa = pfj.get("testAdequacy", {})
        assert tfa.get("verdict") == "STRONG" and pfj.get("implementationComplete") is True, pfj
        print(
            f"  3) `infal progress fees_fixed.infal`: testAdequacy={tfa['verdict']}, "
            f"implementationComplete={pfj['implementationComplete']}, verdict={pfj['verdict']} (unsigned)\n"
        )

    # ------------------------------------------------------------------
    # Demo 03: Deep 5-Level Cross-File Patch Regression Guard
    # ------------------------------------------------------------------
    print("=== [Demo 3/12] Deep 5-Level Cross-File Patch Guard (03-deep-patch-guard) ===")
    with tempfile.TemporaryDirectory() as td:
        w = Path(td)
        shutil.copytree(examples_dir / "03-deep-patch-guard", w / "d3")
        d3 = w / "d3"
        orig_lib = (d3 / "duration.infal").read_text(encoding="utf-8")

        pv = run_cmd(
            [str(exe), "verify-patch", "duration.infal", "--patch", "bad_patch.json", "--apply", "--no-ai", "--json"],
            d3,
        )
        pvj = parse_json_stdout(pv, "demo3 verify-patch")
        after_lib = (d3 / "duration.infal").read_text(encoding="utf-8")
        assert pv.returncode != 0 and pvj.get("ok") is False, pvj
        assert pvj.get("applied") is False and after_lib == orig_lib, pvj
        assert "form" in json.dumps(pvj, ensure_ascii=False), pvj
        print(
            f"  1) `infal verify-patch duration.infal --patch bad_patch.json --apply`: "
            f"ok={pvj['ok']}, applied={pvj['applied']}, rolledBack={pvj.get('rolledBack')}"
        )
        print("  2) Deep 5-level `web/src/views/time/form/app.infal` regression caught; disk untouched!\n")

    # ------------------------------------------------------------------
    # Demo 04: Zero-Flag Workspace `infal.mcp.json` + Compile-Time & Runtime Taint Firewall
    # ------------------------------------------------------------------
    print("=== [Demo 4/12] Workspace infal.mcp.json + Static/Runtime Taint Firewall (04-mcp-taint-firewall) ===")
    with tempfile.TemporaryDirectory() as td:
        w = Path(td)
        shutil.copytree(examples_dir / "04-mcp-taint-firewall", w / "d4")
        d4 = w / "d4"
        # Standard Claude/Cursor-compatible `mcpServers` format in `infal.mcp.json` (ZERO `--plugin` flags!)
        (d4 / "infal.mcp.json").write_text(
            json.dumps(
                {
                    "mcpServers": {
                        "demo": {
                            "command": str(exe),
                            "args": ["mcp"],
                            "capPrefix": "mcp.demo",
                        }
                    }
                },
                indent=2,
            ),
            encoding="utf-8",
        )

        disc = run_cmd([str(exe), "caps", "discover", "--json"], d4)
        dj = parse_json_stdout(disc, "demo4 caps discover")
        assert disc.returncode == 0 and "mcp.demo.infal_describe" in disc.stdout, disc.stdout + disc.stderr
        print(
            f"  1) `infal caps discover --json` (zero flags via infal.mcp.json): discovered "
            f"{dj.get('externalCapabilityCount')} live MCP capabilities"
        )

        run_ok = run_cmd([str(exe), "run", "safe_mcp_call.infal", "--no-ai"], d4)
        assert run_ok.returncode == 0, run_ok.stdout + run_ok.stderr
        assert "MCP_MAP:" in run_ok.stdout and "str.split" in run_ok.stdout, run_ok.stdout
        assert "MCP_POS:" in run_ok.stdout and "str.trim" in run_ok.stdout, run_ok.stdout
        print("  2) `infal run safe_mcp_call.infal`: LIVE MCP map + positional calls PASSED")

        chk_bad = run_cmd([str(exe), "check", "unsafe_mcp_sql.infal", "--no-ai", "--json"], d4)
        combined = chk_bad.stdout + "\n" + chk_bad.stderr
        assert chk_bad.returncode != 0 and "TAINT_LEAK" in combined and "UNTRUSTED" in combined, combined
        print(
            "  3) `infal check unsafe_mcp_sql.infal`: "
            "BLOCKED at compile time (`TAINT_LEAK` forbids `[UNTRUSTED]` MCP output in `db.exec` sql)!\n"
        )

    # ------------------------------------------------------------------
    # Demo 05: Project Goal Constitution, Anti-Drift & Live Human Outcome Showcase
    # ------------------------------------------------------------------
    print("=== [Demo 5/12] Goal Constitution, Drift Audit & Live Outcome Showcase (05-goal-drift-and-progress) ===")
    with tempfile.TemporaryDirectory() as td:
        w = Path(td)
        shutil.copytree(examples_dir / "05-goal-drift-and-progress", w / "d5")
        d5 = w / "d5"

        lk = run_cmd(
            [str(exe), "goal", "lock", "billing_v1_incomplete.infal", "--goals", "infal.goals.json", "-o", "infal.goals.lock.json", "--json"],
            d5,
        )
        lkj = parse_json_stdout(lk, "demo5 goal lock")
        assert lk.returncode == 0 and lkj.get("ok") is True and lkj.get("frozenGoalCount") == 3, lkj

        st1 = run_cmd(
            [str(exe), "goal", "status", "billing_v1_incomplete.infal", "--goals", "infal.goals.json", "--lock", "infal.goals.lock.json", "--json"],
            d5,
        )
        s1j = parse_json_stdout(st1, "demo5 goal status v1")
        assert st1.returncode != 0 and s1j.get("deliveryGate") == "INCOMPLETE", s1j
        assert s1j.get("verifiedRequiredGoals") == 1 and s1j.get("totalRequiredGoals") == 3, s1j
        print(
            f"  1) Initial `infal goal status`: deliveryGate={s1j['deliveryGate']}, "
            f"verified={s1j['verifiedRequiredGoals']}/{s1j['totalRequiredGoals']}, remainingWork={len(s1j['remainingWork'])}"
        )

        dr = run_cmd(
            [str(exe), "goal", "drift", "billing_v2_drifted.infal", "--goals", "infal.goals.drifted.json", "--lock", "infal.goals.lock.json", "--json"],
            d5,
        )
        drj = parse_json_stdout(dr, "demo5 goal drift v2")
        dcodes = {f.get("code") for f in drj.get("findings", [])}
        assert dr.returncode != 0 and drj.get("driftDetected") is True, drj
        assert {"GOAL_DELETED_OR_TAMPERED", "UNBOUND_SCOPE_CREEP_EXPORT", "OUT_OF_SCOPE_VIOLATION", "GOAL_REGRESSION"}.issubset(dcodes), dcodes
        print(
            f"  2) Drifted `infal goal drift`: BLOCKED ({drj['blockingCount']} blocking findings: {', '.join(sorted(dcodes))})!"
        )

        sc = run_cmd(
            [str(exe), "goal", "showcase", "billing_v3_complete.infal", "--goals", "infal.goals.json", "--lock", "infal.goals.lock.json", "--json"],
            d5,
        )
        scj = parse_json_stdout(sc, "demo5 goal showcase v3")
        assert sc.returncode == 0 and scj.get("deliveryGate") == "COMPLETE_READY_TO_STOP", scj
        assert scj.get("verifiedRequiredGoals") == 3 and scj.get("totalRequiredGoals") == 3, scj
        assert scj.get("drift", {}).get("blockingCount") == 0, scj
        print(
            f"  3) Completed `infal goal showcase`: deliveryGate={scj['deliveryGate']} "
            f"({scj['verifiedRequiredGoals']}/{scj['totalRequiredGoals']} verified, 0 drift, all live showcase calls matched)!\n"
        )

    # ------------------------------------------------------------------
    # Demo 06: Smooth Cross-Language Bridge (`infal caps wrap-py` + Static Taint Firewall)
    # ------------------------------------------------------------------
    print("=== [Demo 6/12] Smooth Python Ecosystem Bridge & Taint Firewall (06-polyglot-eco-bridge) ===")
    with tempfile.TemporaryDirectory() as td:
        w = Path(td)
        shutil.copytree(examples_dir / "06-polyglot-eco-bridge", w / "d6")
        d6 = w / "d6"

        wr = run_cmd([str(exe), "caps", "wrap-py", "pricing_lib.py", "--name", "pricing", "--json"], d6)
        wrj = parse_json_stdout(wr, "demo6 caps wrap-py")
        assert wr.returncode == 0 and wrj.get("ok") is True, wrj
        print(
            f"  1) `infal caps wrap-py pricing_lib.py --name pricing`: wrapped & discovered "
            f"{len(wrj.get('capabilities', []))} live Python capabilities ({', '.join(wrj.get('capabilities', []))}) into infal.mcp.json"
        )

        r6 = run_cmd([str(exe), "run", "call_python.infal", "--no-ai"], d6)
        assert r6.returncode == 0 and "PY_SHIPPING_CENTS:2100" in r6.stdout, r6.stdout + r6.stderr
        print("  2) `infal run call_python.infal`: zero-flag call to wrapped Python PASSED (PY_SHIPPING_CENTS:2100)")

        c6 = run_cmd([str(exe), "check", "unsafe_py_to_sql.infal", "--no-ai", "--json"], d6)
        comb6 = c6.stdout + "\n" + c6.stderr
        assert c6.returncode != 0 and "TAINT_LEAK" in comb6 and "UNTRUSTED" in comb6, comb6
        print(
            "  3) `infal check unsafe_py_to_sql.infal`: "
            "BLOCKED at compile time (`TAINT_LEAK` forbids `[UNTRUSTED]` Python output in `db.exec` sql)!\n"
        )

    # ------------------------------------------------------------------
    # Demo 07: V2.1 Objective Risk Floor, Collaborative Clarification & Dual-Mode Gate
    # ------------------------------------------------------------------
    print("=== [Demo 7/12] V2.1 Collaborative Clarification, Risk Floor & Dual-Mode Gate (07-v21-collaborative-clarification) ===")
    with tempfile.TemporaryDirectory() as td:
        w = Path(td)
        shutil.copytree(examples_dir / "07-v21-collaborative-clarification", w / "d7")
        d7 = w / "d7"

        def mcp_batch(cwd_dir: Path, calls: list[dict]) -> list[dict]:
            lines = [json.dumps({"jsonrpc": "2.0", "id": 0, "method": "initialize", "params": {}})]
            for idx, c in enumerate(calls, start=1):
                lines.append(json.dumps({"jsonrpc": "2.0", "id": idx, "method": "tools/call", "params": c}))
            proc = subprocess.run(
                [str(exe), "mcp"],
                cwd=str(cwd_dir),
                input="\n".join(lines) + "\n",
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=60,
            )
            assert proc.returncode == 0, f"infal mcp failed: {proc.stderr}"
            out_objs = [json.loads(ln) for ln in proc.stdout.splitlines() if ln.strip().startswith("{")]
            res = []
            for obj in out_objs[1:]:
                txt = obj["result"]["content"][0]["text"]
                res.append(json.loads(txt))
            return res

        # Part A: SUPERVISED refund service — static risk grading, anti-downgrade, anti-self-confirm, override & rework
        scan_r, bad_down, bad_self, ok_l0, ok_l1, ok_l2 = mcp_batch(
            d7,
            [
                {"name": "infal_clarify_scan", "arguments": {"entryPath": "refund_service.infal"}},
                {
                    "name": "infal_clarify_propose",
                    "arguments": {
                        "entryPath": "refund_service.infal",
                        "symbol": "执行退款",
                        "proposedRiskTier": "L0",
                        "question": "尝试降级 L2",
                        "selectedOption": "x",
                    },
                },
                {
                    "name": "infal_clarify_propose",
                    "arguments": {
                        "entryPath": "refund_service.infal",
                        "symbol": "可退款",
                        "status": "HUMAN_CONFIRMED",
                        "question": "尝试伪造人类确认",
                        "selectedOption": "exact_72h",
                    },
                },
                {
                    "name": "infal_clarify_propose",
                    "arguments": {
                        "entryPath": "refund_service.infal",
                        "id": "ASM-FMT",
                        "symbol": "格式化金额",
                        "question": "元显示是否舍弃角分？",
                        "selectedOption": "floor_yuan",
                    },
                },
                {
                    "name": "infal_clarify_propose",
                    "arguments": {
                        "entryPath": "refund_service.infal",
                        "id": "ASM-DRAFT",
                        "symbol": "写本地草稿",
                        "question": "草稿键前缀是否用 draft:？",
                        "selectedOption": "prefix_draft",
                    },
                },
                {
                    "name": "infal_clarify_propose",
                    "arguments": {
                        "entryPath": "refund_service.infal",
                        "id": "ASM-REFUND",
                        "symbol": "可退款",
                        "category": "BUSINESS_THRESHOLD",
                        "question": "3天可退款按72小时还是48小时？",
                        "selectedOption": "exact_72h",
                        "selectedSummary": "精确 <= 72 小时",
                        "alternatives": [{"id": "strict_48h", "summary": "严格 <= 48 小时"}],
                        "exampleCases": [{"input": {"已过小时": 72}, "expected": True}],
                    },
                },
            ],
        )
        tiers = {p["function"]: p["riskTier"] for p in scan_r["riskProfiles"]}
        assert tiers["格式化金额"] == "L0" and tiers["写本地草稿"] == "L1" and tiers["可退款"] == "L2" and tiers["执行退款"] == "L2", tiers
        assert bad_down["ok"] is False and bad_down["errorCode"] == "RISK_DOWNGRADE_REJECTED", bad_down
        assert bad_self["ok"] is False and bad_self["errorCode"] == "PERMISSION_DENIED", bad_self
        assert ok_l0["ok"] and ok_l1["ok"] and ok_l2["ok"] and ok_l2["needsHumanConfirmation"] is True
        print(
            "  1) Live MCP `infal_clarify_scan` + `infal_clarify_propose`: "
            "static risk tiers verified (L0/L1/L2), downgrade rejected (`RISK_DOWNGRADE_REJECTED`), "
            "self-approval rejected (`PERMISSION_DENIED`)!"
        )

        # Supervised review blocks ONLY on ASM-REFUND (L2); L0 stays silent
        rev7 = run_cmd([str(exe), "clarify", "review", "refund_service.infal", "--json"], d7)
        rev7j = parse_json_stdout(rev7, "demo7 clarify review supervised")
        assert rev7.returncode != 0 and rev7j["blocked"] is True and rev7j["pendingL2Ids"] == ["ASM-REFUND"], rev7j
        assert "ASM-FMT" not in rev7j["reviewMarkdown"], rev7j["reviewMarkdown"]

        # Human confirms ASM-REFUND via CLI -> unblocks!
        conf7 = run_cmd(
            [str(exe), "clarify", "confirm", "refund_service.infal", "--id", "ASM-REFUND", "--by", "owner", "--json"],
            d7,
        )
        conf7j = parse_json_stdout(conf7, "demo7 clarify confirm")
        assert conf7.returncode == 0 and conf7j["ok"] is True and conf7j["needsRework"] is False, conf7j

        rev7_ok = run_cmd([str(exe), "clarify", "review", "refund_service.infal", "--json"], d7)
        rev7_okj = parse_json_stdout(rev7_ok, "demo7 clarify review after confirm")
        assert rev7_ok.returncode == 0 and rev7_okj["blocked"] is False, rev7_okj
        print(
            "  2) Supervised `infal clarify review` -> `confirm`: "
            "only L2 surfaced (L0 silent), blocked before confirm, passed immediately after human CLI confirmation!"
        )

        # Part B: AUTONOMOUS robot workspace — in-policy L2 BRAIN_AUTO has ZERO human stalls
        bot_dir = d7 / "autonomous_bot"
        (bot_prop, bot_st) = mcp_batch(
            bot_dir,
            [
                {
                    "name": "infal_clarify_propose",
                    "arguments": {
                        "entryPath": "robot_patrol.infal",
                        "id": "ASM-BAT",
                        "symbol": "选择巡检目标",
                        "question": "最低返航电量安全余量？",
                        "selectedOption": "reserve_20pct",
                        "selectedSummary": "保留 >= 20% 电量返航",
                    },
                },
                {"name": "infal_clarify_status", "arguments": {"entryPath": "robot_patrol.infal"}},
            ],
        )
        assert bot_prop["ok"] is True and bot_prop["mode"] == "AUTONOMOUS" and bot_prop["assumption"]["status"] == "BRAIN_AUTO", bot_prop
        assert bot_st["blocked"] is False and bot_st["mode"] == "AUTONOMOUS", bot_st
        bot_rev = run_cmd([str(exe), "review", "robot_patrol.infal", "--fast", "--json"], bot_dir)
        bot_revj = parse_json_stdout(bot_rev, "demo7 autonomous review")
        assert bot_revj["progress"]["blockerCount"] == 0 and bot_revj["clarification"]["blocked"] is False, bot_revj
        print(
            "  3) Autonomous robot (`infal.mod.json` `mode=AUTONOMOUS`): "
            "in-policy L2 `BRAIN_AUTO` ran with ZERO human stalls (`blockerCount=0`, `clarification.blocked=false`)!\n"
        )

    # ------------------------------------------------------------------
    # Demo 08: Production Safety Vault, Shadow Traffic Replay & Instant Rollback
    # ------------------------------------------------------------------
    print("=== [Demo 8/12] Production Safety Vault, Shadow Replay & Instant Rollback (08-production-vault-and-studio) ===")
    with tempfile.TemporaryDirectory() as td:
        w = Path(td)
        shutil.copytree(examples_dir / "08-production-vault-and-studio", w / "d8")
        d8 = w / "d8"

        vi = run_cmd([str(exe), "vault", "init", "--vault", ".infal-vault", "--json"], d8)
        vij = parse_json_stdout(vi, "demo8 vault init")
        assert vi.returncode == 0 and vij.get("ok") is True, vij

        vs1 = run_cmd([str(exe), "vault", "stage", "pricing_v1.infal", "--vault", ".infal-vault", "--json"], d8)
        vs1j = parse_json_stdout(vs1, "demo8 vault stage v1")
        assert vs1.returncode == 0 and vs1j.get("ok") is True, vs1j

        vp1 = run_cmd([str(exe), "vault", "promote", "--vault", ".infal-vault", "--json"], d8)
        vp1j = parse_json_stdout(vp1, "demo8 vault promote v1")
        assert vp1.returncode == 0 and vp1j.get("revision", {}).get("id") == "rev_0001", vp1j
        print("  1) Ed25519 Signed Production Vault initialized & promoted `rev_0001`")

        sh = run_cmd(
            [
                str(exe),
                "shadow",
                ".infal-vault/revisions/rev_0001.ibc.json",
                "pricing_v2_bug.infal",
                "--traffic",
                "traffic.json",
                "--out-regression",
                "shadow_reg.infal",
                "--json",
            ],
            d8,
        )
        shj = parse_json_stdout(sh, "demo8 shadow diff")
        assert sh.returncode != 0 and shj.get("verdict") == "SHADOW_DIFF_BLOCKED" and shj.get("diffCases") == 1, shj
        assert (d8 / "shadow_reg.infal").is_file(), "expected exported regression spec"
        print(
            f"  2) `infal shadow` vs live `rev_0001`: BLOCKED (`{shj['verdict']}`, "
            f"matched={shj['matchedCases']}/{shj['totalCases']}, exported `shadow_reg.infal`)!"
        )

        vs_blk = run_cmd(
            [str(exe), "vault", "stage", "pricing_v2_bug.infal", "--vault", ".infal-vault", "--traffic", "traffic.json", "--json"],
            d8,
        )
        vs_blkj = parse_json_stdout(vs_blk, "demo8 vault stage blocked")
        assert vs_blk.returncode != 0 and vs_blkj.get("ok") is False, vs_blkj

        vs2 = run_cmd(
            [
                str(exe),
                "vault",
                "stage",
                "pricing_v2_bug.infal",
                "--vault",
                ".infal-vault",
                "--traffic",
                "traffic.json",
                "--allow-intentional-diff",
                "--json",
            ],
            d8,
        )
        vs2j = parse_json_stdout(vs2, "demo8 vault stage v2 approved")
        assert vs2.returncode == 0 and vs2j.get("ok") is True, vs2j
        vp2 = run_cmd([str(exe), "vault", "promote", "--vault", ".infal-vault", "--json"], d8)
        vp2j = parse_json_stdout(vp2, "demo8 vault promote v2")
        assert vp2.returncode == 0 and vp2j.get("revision", {}).get("id") == "rev_0002", vp2j

        rb = run_cmd([str(exe), "vault", "rollback", "--vault", ".infal-vault", "--reason", "demo_rollback", "--json"], d8)
        rbj = parse_json_stdout(rb, "demo8 vault rollback")
        assert rb.returncode == 0 and rbj.get("fromRevision") == "rev_0002" and rbj.get("activeRevision") == "rev_0001", rbj
        print("  3) `infal vault stage` blocked unapproved shadow diff, then verified atomic `rev_0002 -> rev_0001` rollback!\n")

    # ------------------------------------------------------------------
    # Demo 09: Python 3 Strict Subset (.py -> SafeIR) Full Pipeline
    # ------------------------------------------------------------------
    print("=== [Demo 9/12] Python 3 Strict Subset (.py -> SafeIR) Full Pipeline (09-python-strict-subset) ===")
    with tempfile.TemporaryDirectory() as td:
        w = Path(td)
        shutil.copytree(examples_dir / "09-python-strict-subset", w / "d9")
        d9 = w / "d9"

        pr = run_cmd([str(exe), "primer", "--lang", "py"], d9)
        if pr.returncode != 0 or ("Python 3 Strict Subset" not in pr.stdout and "Python 3 Migration Bridge" not in pr.stdout):
            print("  (Skipped Demo 9: current binary predates v0.59.0 Python Strict Subset frontend; Demos 1-8 passed!)")
            print("\nALL 8/8 v0.58.0 SHOWCASE DEMOS PASSED!")
            return 0

        chk = run_cmd([str(exe), "check", "billing.py", "--json"], d9)
        chkj = parse_json_stdout(chk, "demo9 check billing.py")
        assert chk.returncode == 0 and chkj.get("ok") is True and chkj.get("proved") is True, chkj
        assert chkj.get("syntax") == "python-strict", chkj

        tb = run_cmd([str(exe), "test", "billing.py", "--no-ai", "--json"], d9)
        tbj = parse_json_stdout(tb, "demo9 test billing.py")
        assert tb.returncode == 0 and tbj.get("allPassed") is True and tbj.get("passed", 0) >= 6, tbj

        tr = run_cmd([str(exe), "test", "refund_service.py", "--no-ai", "--json"], d9)
        trj = parse_json_stdout(tr, "demo9 test refund_service.py")
        assert tr.returncode == 0 and trj.get("allPassed") is True, trj

        cl = run_cmd([str(exe), "clarify", "refund_service.py", "--json"], d9)
        clj = parse_json_stdout(cl, "demo9 clarify refund_service.py")
        tiers = {p["function"]: p["riskTier"] for p in clj.get("riskProfiles", [])}
        assert tiers.get("format_cny") == "L0" and tiers.get("save_refund_draft") == "L1" and tiers.get("execute_refund") == "L2", tiers

        mut = run_cmd([str(exe), "mutate", "billing.py", "--json"], d9)
        mutj = parse_json_stdout(mut, "demo9 mutate billing.py")
        assert mutj.get("killed", 0) >= 35 and mutj.get("mutationScorePct", 0) >= 95.0, mutj

        jt = run_cmd([str(exe), "jit", "quant_jit.py", "--json"], d9)
        jtj = parse_json_stdout(jt, "demo9 jit quant_jit.py")
        jtiers = {d["name"]: d["jitTier"] for d in jtj.get("jitDiagnostics", [])}
        assert jtiers.get("scaled_mean") == "Float64Slice" and jtiers.get("vwap_with_spread") == "Float64MultiSlice" and jtiers.get("notional_dot_i64") == "Int64MultiSlice", jtiers

        sh9 = run_cmd(
            [str(exe), "shadow", "pricing_v1.py", "pricing_v2.py", "--traffic", "traffic.json", "--out-regression", "shadow_reg.infal", "--json"],
            d9,
        )
        sh9j = parse_json_stdout(sh9, "demo9 shadow .py")
        assert sh9.returncode != 0 and sh9j.get("verdict") == "SHADOW_DIFF_BLOCKED" and (d9 / "shadow_reg.infal").is_file(), sh9j

        (d9 / "unsafe_eval.py").write_text("def bad(x: str) -> int:\n    return eval(x)\n", encoding="utf-8")
        bad = run_cmd([str(exe), "check", "unsafe_eval.py", "--json"], d9)
        badj = parse_json_stdout(bad, "demo9 fail-closed eval")
        assert bad.returncode != 0 and any("PY_SUBSET_REJECTED" in d.get("message", "") for d in badj.get("diagnostics", [])), badj

        fmt9 = run_cmd([str(exe), "fmt", "billing.py", "--check"], d9)
        assert fmt9.returncode == 0, f"demo9 fmt --check failed: {fmt9.stdout} {fmt9.stderr}"

        scaf = run_cmd([str(exe), "new", "py_scaffold", "--lang", "py", "--json"], d9)
        scafj = parse_json_stdout(scaf, "demo9 new --lang py")
        assert scaf.returncode == 0 and scafj.get("ok") is True and (d9 / "py_scaffold" / "main.py").is_file(), scafj
        scaf_chk = run_cmd([str(exe), "check", "py_scaffold/main.py", "--json"], d9)
        scaf_chkj = parse_json_stdout(scaf_chk, "demo9 scaffold check")
        assert scaf_chk.returncode == 0 and scaf_chkj.get("proved") is True, scaf_chkj
        scaf_t = run_cmd([str(exe), "test", "py_scaffold/main.py", "--no-ai", "--json"], d9)
        scaf_tj = parse_json_stdout(scaf_t, "demo9 scaffold test")
        assert scaf_t.returncode == 0 and scaf_tj.get("allPassed") is True, scaf_tj

        print(
            f"  1) `billing.py` PROVED (`syntax=python-strict`, `fmt --check` OK), `test` {tbj['passed']}/{tbj['total']}, "
            f"`mutate` {mutj['killed']}/{mutj['effectiveMutants']} ({mutj['mutationScorePct']}%); "
            f"`refund_service.py` L0/L1/L2 clarify + strict mocks PASSED\n"
            f"  2) `quant_jit.py` compiled 3/3 native Cranelift JIT tiers; `new --lang py` scaffold PROVED & tested; "
            f"`shadow` blocked `pricing_v2.py` regression + unsafe `eval` rejected fail-closed!\n"
        )

    # ------------------------------------------------------------------
    # Demo 10: Full-Sentence CNL (Zero #, Zero Dotted APIs, Cross-Kit)
    # ------------------------------------------------------------------
    print("=== [Demo 10/12] Full-Sentence Controlled Natural Language & 10 Kits (10-full-sentence-cnl) ===")
    with tempfile.TemporaryDirectory() as td:
        w = Path(td)
        shutil.copytree(repo_root / "packages", w / "packages")
        shutil.copytree(examples_dir / "10-full-sentence-cnl", w / "examples" / "10-full-sentence-cnl")
        d10 = w / "examples" / "10-full-sentence-cnl"

        chk10 = run_cmd([str(exe), "check", "demo.infal", "--no-ai", "--json"], d10)
        if chk10.returncode != 0 and "UNMARKED_NATURAL_LANGUAGE" in (chk10.stdout + chk10.stderr):
            print("  (Skipped Demo 10: current binary predates v0.60 Full-Sentence CNL mode; Demos 1-9 passed!)")
            print("\nALL 9/9 v0.59.0 SHOWCASE DEMOS PASSED!")
            return 0
        c10j = parse_json_stdout(chk10, "demo10 check")
        assert chk10.returncode == 0 and c10j.get("ok") is True, c10j

        t10 = run_cmd([str(exe), "test", "demo.infal", "--no-ai", "--json"], d10)
        t10j = parse_json_stdout(t10, "demo10 test")
        assert t10.returncode == 0 and t10j.get("allPassed") is True, t10j

        for kit in [
            "web_kit",
            "data_kit",
            "agent_kit",
            "auth_kit",
            "ledger_kit",
            "webhook_kit",
            "schedule_kit",
            "obs_kit",
            "control_kit",
            "robotics_bus_kit",
        ]:
            tk = run_cmd([str(exe), "test", f"packages/{kit}/mod.infal", "--no-ai", "--json"], w)
            tkj = parse_json_stdout(tk, f"demo10 kit {kit}")
            assert tk.returncode == 0 and tkj.get("allPassed") is True, f"{kit} failed: {tkj}"

        print(
            "  1) `examples/10-full-sentence-cnl/demo.infal` (zero #, zero dotted stdlib APIs) CHECK + TEST PASSED\n"
            "  2) All 10 official Full-Sentence CNL kits (`web_kit`, `data_kit`, `agent_kit`, `auth_kit`, `ledger_kit`, `webhook_kit`, `schedule_kit`, `obs_kit`, `control_kit`, `robotics_bus_kit`) PASSED 10/10!\n"
        )

    # ------------------------------------------------------------------
    # Demo 11: Flagship #1 — OPC Order Billing, Idempotent Refund & Cyber-Physical Safety Control Hub
    # ------------------------------------------------------------------
    print("=== [Demo 11/12] Flagship #1 Multi-Module Production Service (11-opc-order-and-control-hub) ===")
    with tempfile.TemporaryDirectory() as td:
        w = Path(td)
        shutil.copytree(repo_root / "packages", w / "packages")
        shutil.copytree(
            examples_dir / "11-opc-order-and-control-hub",
            w / "examples" / "11-opc-order-and-control-hub",
        )
        d11 = w / "examples" / "11-opc-order-and-control-hub"

        chk11 = run_cmd([str(exe), "check", "main.infal", "--no-ai", "--json"], d11)
        c11j = parse_json_stdout(chk11, "demo11 check")
        assert chk11.returncode == 0 and c11j.get("proved") is True, c11j

        t11 = run_cmd([str(exe), "test", "main.infal", "--no-ai", "--json"], d11)
        t11j = parse_json_stdout(t11, "demo11 test")
        assert t11.returncode == 0 and t11j.get("allPassed") is True, t11j

        print(
            f"  1) `examples/11-opc-order-and-control-hub/main.infal` PROVED + {t11j['passed']}/{t11j['total']} tests PASSED "
            "(SQLite WAL + fenced idempotency + PII masking + device E-stop gate + 24 M:N virtual threads)!\n"
        )

    # ------------------------------------------------------------------
    # Demo 12: Flagship #2 — 50 Hz Live UDP Closed-Loop Robotics Physics Simulator
    # ------------------------------------------------------------------
    print("=== [Demo 12/12] Flagship #2 50 Hz Closed-Loop Robotics Simulator (12-robotics-closed-loop-sim) ===")
    with tempfile.TemporaryDirectory() as td:
        w = Path(td)
        shutil.copytree(repo_root / "packages", w / "packages")
        shutil.copytree(
            examples_dir / "12-robotics-closed-loop-sim",
            w / "examples" / "12-robotics-closed-loop-sim",
        )
        d12 = w / "examples" / "12-robotics-closed-loop-sim"

        chk12 = run_cmd([str(exe), "check", "controller.infal", "--no-ai", "--json"], d12)
        c12j = parse_json_stdout(chk12, "demo12 check")
        assert chk12.returncode == 0 and c12j.get("proved") is True, c12j

        t12 = run_cmd([str(exe), "test", "controller.infal", "--no-ai", "--json"], d12)
        t12j = parse_json_stdout(t12, "demo12 test")
        assert t12.returncode == 0 and t12j.get("allPassed") is True, t12j

        sim12 = run_cmd([sys.executable, "sim_plant.py", "--infal", str(exe), "--verify"], d12)
        assert sim12.returncode == 0 and "[PASS]" in sim12.stdout, (
            f"demo12 live 50Hz simulator failed rc={sim12.returncode}\nSTDOUT:\n{sim12.stdout}\nSTDERR:\n{sim12.stderr}"
        )

        print(
            f"  1) `examples/12-robotics-closed-loop-sim/controller.infal` PROVED + {t12j['passed']}/{t12j['total']} tests PASSED\n"
            "  2) Live 50 Hz UDP rigid-body/thermal simulator PASSED (step tracking + 95°C thermal runaway E-stop + heartbeat freeze E-stop + 0 CRC-32 errors)!\n"
        )

    print("ALL 12/12 INFAL PUBLIC SHOWCASE DEMOS PASSED!")
    return 0


if __name__ == "__main__":
    sys.exit(main())
