#!/usr/bin/env python3
"""Run all 3 Infal public showcase demos end-to-end in isolated temp directories.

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
    # Demo 01: Anti-Self-Deception (Buggy Code + Weak Tests)
    # ------------------------------------------------------------------
    print("=== [Demo 1/3] Anti-Weak-Test Mutation Gate (01-anti-weak-test) ===")
    with tempfile.TemporaryDirectory() as td:
        w = Path(td)
        shutil.copytree(examples_dir / "01-anti-weak-test", w / "d1")
        d1 = w / "d1"

        t_weak = run_cmd([str(exe), "test", "fees_weak.pons", "--json"], d1)
        tj = parse_json_stdout(t_weak, "demo1 test weak")
        assert tj.get("allPassed") is True, f"expected weak unit test to pass: {tj}"
        print(f"  1) Ordinary `infal test fees_weak.pons`: PASSED ({tj['passed']}/{tj['total']}) — bug hidden!")

        p_weak = run_cmd([str(exe), "progress", "fees_weak.pons", "--json"], d1)
        pj = parse_json_stdout(p_weak, "demo1 progress weak")
        assert pj.get("verdict") == "BLOCKED" and pj.get("readyToShip") is False, pj
        ta = pj.get("testAdequacy", {})
        assert ta.get("verdict") == "WEAK", pj
        print(
            f"  2) `infal progress fees_weak.pons`: verdict={pj['verdict']}, "
            f"completionPct={pj['completionPct']}%, testAdequacy={ta['verdict']} "
            f"(killed={ta.get('killedByTests')}/{ta.get('effectiveMutants')}) -> CAUGHT!"
        )

        p_fixed = run_cmd([str(exe), "progress", "fees_fixed.pons", "--json"], d1)
        pfj = parse_json_stdout(p_fixed, "demo1 progress fixed")
        tfa = pfj.get("testAdequacy", {})
        assert tfa.get("verdict") == "STRONG" and pfj.get("implementationComplete") is True, pfj
        print(
            f"  3) `infal progress fees_fixed.pons`: testAdequacy={tfa['verdict']}, "
            f"implementationComplete={pfj['implementationComplete']}, verdict={pfj['verdict']} (unsigned)\n"
        )

    # ------------------------------------------------------------------
    # Demo 02: Deep 5-Level Cross-File Patch Regression Guard
    # ------------------------------------------------------------------
    print("=== [Demo 2/3] Deep 5-Level Cross-File Patch Guard (02-deep-patch-guard) ===")
    with tempfile.TemporaryDirectory() as td:
        w = Path(td)
        shutil.copytree(examples_dir / "02-deep-patch-guard", w / "d2")
        d2 = w / "d2"
        orig_lib = (d2 / "duration.pons").read_text(encoding="utf-8")

        pv = run_cmd(
            [str(exe), "verify-patch", "duration.pons", "--patch", "bad_patch.json", "--apply", "--json"],
            d2,
        )
        pvj = parse_json_stdout(pv, "demo2 verify-patch")
        after_lib = (d2 / "duration.pons").read_text(encoding="utf-8")
        assert pv.returncode != 0 and pvj.get("ok") is False, pvj
        assert pvj.get("applied") is False and after_lib == orig_lib, pvj
        assert "form" in json.dumps(pvj, ensure_ascii=False), pvj
        print(
            f"  1) `infal verify-patch duration.pons --patch bad_patch.json --apply`: "
            f"ok={pvj['ok']}, applied={pvj['applied']}, rolledBack={pvj.get('rolledBack')}"
        )
        print("  2) Deep 5-level `web/src/views/time/form/app.pons` regression caught; disk untouched!\n")

    # ------------------------------------------------------------------
    # Demo 03: Native MCP Client Bridge + TAINT_UNTRUSTED Firewall
    # ------------------------------------------------------------------
    print("=== [Demo 3/3] Native MCP Client Bridge + Taint Firewall (03-mcp-taint-firewall) ===")
    with tempfile.TemporaryDirectory() as td:
        w = Path(td)
        shutil.copytree(examples_dir / "03-mcp-taint-firewall", w / "d3")
        d3 = w / "d3"
        (d3 / "mcp_plugin.json").write_text(
            json.dumps(
                {
                    "name": "@demo/local-mcp",
                    "version": "1.0.0",
                    "runtime": "mcp",
                    "capPrefix": "mcp.demo",
                    "command": [str(exe), "mcp"],
                },
                indent=2,
            ),
            encoding="utf-8",
        )

        disc = run_cmd([str(exe), "caps", "discover", "--plugin", "mcp_plugin.json", "--json"], d3)
        dj = parse_json_stdout(disc, "demo3 caps discover")
        assert disc.returncode == 0 and "mcp.demo.infal_describe" in disc.stdout, disc.stdout + disc.stderr
        print(
            f"  1) `infal caps discover --plugin mcp_plugin.json`: discovered "
            f"{dj.get('externalCapabilityCount')} live MCP capabilities"
        )

        run_ok = run_cmd([str(exe), "run", "safe_mcp_call.pons", "--plugin", "mcp_plugin.json"], d3)
        assert run_ok.returncode == 0, run_ok.stdout + run_ok.stderr
        assert "MCP_MAP:" in run_ok.stdout and "str.split" in run_ok.stdout, run_ok.stdout
        assert "MCP_POS:" in run_ok.stdout and "str.trim" in run_ok.stdout, run_ok.stdout
        print("  2) `infal run safe_mcp_call.pons --plugin mcp_plugin.json`: LIVE MCP map + positional calls PASSED")

        run_bad = run_cmd([str(exe), "run", "unsafe_mcp_sql.pons", "--plugin", "mcp_plugin.json"], d3)
        combined = run_bad.stdout + "\n" + run_bad.stderr
        assert run_bad.returncode != 0 and "PLUGIN_TAINT_BLOCK" in combined and "UNTRUSTED" in combined, combined
        print(
            "  3) `infal run unsafe_mcp_sql.pons --plugin mcp_plugin.json`: "
            "BLOCKED at runtime (`PLUGIN_TAINT_BLOCK` forbids `[UNTRUSTED]` in `db.exec` sql)!\n"
        )

    print("ALL 3/3 INFAL PUBLIC SHOWCASE DEMOS PASSED!")
    return 0


if __name__ == "__main__":
    sys.exit(main())
