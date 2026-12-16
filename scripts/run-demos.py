#!/usr/bin/env python3
"""Run all 6 Infal public showcase demos end-to-end in isolated temp directories.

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
    print("=== [Demo 1/6] Natural-Language Requirement & Effect Verification (01-nl-requirement-guard) ===")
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
    print("=== [Demo 2/6] Anti-Weak-Test Mutation Gate (02-anti-weak-test) ===")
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
    print("=== [Demo 3/6] Deep 5-Level Cross-File Patch Guard (03-deep-patch-guard) ===")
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
    print("=== [Demo 4/6] Workspace infal.mcp.json + Static/Runtime Taint Firewall (04-mcp-taint-firewall) ===")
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
    print("=== [Demo 5/6] Goal Constitution, Drift Audit & Live Outcome Showcase (05-goal-drift-and-progress) ===")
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
    print("=== [Demo 6/6] Smooth Python Ecosystem Bridge & Taint Firewall (06-polyglot-eco-bridge) ===")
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

    print("ALL 6/6 INFAL PUBLIC SHOWCASE DEMOS PASSED!")
    return 0


if __name__ == "__main__":
    sys.exit(main())
