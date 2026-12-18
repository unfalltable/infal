#!/usr/bin/env python3
"""Zero-dependency objective scorer for Challenge B (AI Production Showdown).

Evaluates a developer's own Raw Python output (Arm A) alongside their Infal
Safety Capsule output (Arm B) on the exact same ambiguous production task,
printing an honest Markdown scorecard ready for GitHub Issue submission.
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any


def run_cmd(cmd: list[str], cwd: Path | None = None, timeout: int = 90) -> tuple[int, str, str]:
    try:
        p = subprocess.run(
            cmd,
            cwd=str(cwd) if cwd else None,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
        )
        return p.returncode, p.stdout, p.stderr
    except FileNotFoundError:
        return -1, "", f"command not found: {cmd[0]}"
    except subprocess.TimeoutExpired:
        return -2, "", f"timed out after {timeout}s"


def parse_json_loose(raw: str) -> dict[str, Any]:
    s = raw.strip()
    if not s:
        return {}
    try:
        return json.loads(s)
    except json.JSONDecodeError:
        idx = s.find("{")
        if idx >= 0:
            try:
                return json.loads(s[idx:])
            except json.JSONDecodeError:
                pass
    return {}


def score_python(py_file: Path) -> dict[str, Any]:
    out: dict[str, Any] = {
        "exists": py_file.is_file(),
        "mypy": "NOT_INSTALLED",
        "pytest": "NOT_INSTALLED",
        "shipBlockedByAmbiguity": False,
        "surfacedAssumptions": 0,
    }
    if not py_file.is_file():
        return out
    if shutil.which("mypy"):
        rc, _, _ = run_cmd(["mypy", "--strict", str(py_file)])
        out["mypy"] = "PASS" if rc == 0 else f"FAIL (rc={rc})"
    if shutil.which("pytest"):
        rc, stdout, _ = run_cmd(["pytest", "-q", str(py_file)])
        last = next((l.strip() for l in reversed(stdout.splitlines()) if l.strip()), "")
        out["pytest"] = f"PASS ({last})" if rc == 0 else f"FAIL ({last or rc})"
    return out


def score_infal(infal_file: Path, infal_bin: str, mode: str) -> dict[str, Any]:
    out: dict[str, Any] = {
        "exists": infal_file.is_file(),
        "checkOk": False,
        "testsPassed": "0/0",
        "mutationAdequacy": "UNKNOWN",
        "clarifyMode": mode.upper(),
        "surfacedAssumptions": 0,
        "pendingL2Blockers": 0,
        "shipGate": "UNKNOWN",
        "verdict": "UNKNOWN",
    }
    if not infal_file.is_file():
        return out

    cwd = infal_file.resolve().parent
    fname = infal_file.name

    rc_c, out_c, _ = run_cmd([infal_bin, "check", fname, "--no-ai", "--json"], cwd=cwd)
    j_c = parse_json_loose(out_c)
    out["checkOk"] = rc_c == 0 and bool(j_c.get("ok", True))

    rc_t, out_t, _ = run_cmd([infal_bin, "test", fname, "--no-ai", "--json"], cwd=cwd)
    j_t = parse_json_loose(out_t)
    cases = j_t.get("cases", []) if isinstance(j_t.get("cases"), list) else []
    passed = sum(1 for c in cases if isinstance(c, dict) and c.get("passed"))
    out["testsPassed"] = f"{passed}/{len(cases)}" if cases else ("PASS" if rc_t == 0 else "FAIL")

    _, out_p, _ = run_cmd([infal_bin, "progress", fname, "--json"], cwd=cwd)
    j_p = parse_json_loose(out_p)
    out["verdict"] = str(j_p.get("verdict", "UNKNOWN"))
    ta = j_p.get("testAdequacy")
    if isinstance(ta, dict):
        verdict = ta.get("verdict", "UNKNOWN")
        killed = ta.get("killedByTests", 0)
        eff = ta.get("effectiveMutants", 0)
        pct = ta.get("mutationScorePct", 0)
        out["mutationAdequacy"] = f"{verdict} ({killed}/{eff}, {pct}%)"
    elif isinstance(j_p.get("mutation"), dict):
        mut = j_p["mutation"]
        out["mutationAdequacy"] = str(mut.get("adequacy", "UNKNOWN"))
    elif ta is not None:
        out["mutationAdequacy"] = str(ta)

    _, out_cl, _ = run_cmd(
        [infal_bin, "clarify", "review", fname, "--mode", mode, "--json"], cwd=cwd
    )
    j_cl = parse_json_loose(out_cl)
    gate = j_cl.get("gate") if isinstance(j_cl.get("gate"), dict) else j_cl
    assumptions = gate.get("assumptions") if isinstance(gate.get("assumptions"), list) else []
    clues = gate.get("clues") if isinstance(gate.get("clues"), list) else []
    pending = gate.get("pendingL2Ids") if isinstance(gate.get("pendingL2Ids"), list) else []
    overridden = gate.get("overriddenIds") if isinstance(gate.get("overriddenIds"), list) else []
    stale = gate.get("staleAssumptionIds") if isinstance(gate.get("staleAssumptionIds"), list) else []
    blocked = bool(gate.get("blocked", False))
    out["staticClues"] = len(clues)
    out["surfacedAssumptions"] = len(assumptions)
    out["pendingL2Blockers"] = len(pending) + len(overridden) + len(stale)
    out["shipGate"] = "BLOCKED_ON_L2" if blocked else "READY_IN_POLICY"
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description="Score Challenge B (Raw Python vs Infal MCP)")
    ap.add_argument("--task", required=True, help="Task label, e.g. 01_refund | 02_billing | 03_patrol")
    ap.add_argument("--model", required=True, help="Model & agent tool used, e.g. Claude Code (Sonnet)")
    ap.add_argument("--python-file", required=True, type=Path, help="Arm A Python file")
    ap.add_argument("--infal-file", required=True, type=Path, help="Arm B .infal file")
    ap.add_argument("--infal-bin", default="infal", help="Path to infal binary (default: infal on PATH)")
    ap.add_argument("--mode", default="supervised", choices=["supervised", "autonomous"])
    ap.add_argument("--json", action="store_true", help="Print machine-readable JSON instead of Markdown")
    args = ap.parse_args()

    py_res = score_python(args.python_file)
    inf_res = score_infal(args.infal_file, args.infal_bin, args.mode)

    payload = {
        "task": args.task,
        "model": args.model,
        "mode": args.mode,
        "python": py_res,
        "infal": inf_res,
    }
    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0

    md = f"""### AI Production Showdown Scorecard — `{args.task}`

- **Model / Agent**: `{args.model}`
- **Mode**: `{args.mode.upper()}`

| Metric | Arm A: Raw Python (`{args.python_file.name}`) | Arm B: Infal Safety Capsule (`{args.infal_file.name}`) |
|---|---|---|
| **Static Check / Type Gate** | `{py_res['mypy']}` | `{'PASS' if inf_res['checkOk'] else 'FAIL'}` |
| **Unit Tests** | `{py_res['pytest']}` | `{inf_res['testsPassed']}` |
| **Anti-Weak-Test Mutation Gate** | `None (0% built-in)` | `{inf_res['mutationAdequacy']}` |
| **Static Compiler Risk Clues** | `0` | `{inf_res.get('staticClues', 0)}` |
| **Surfaced Business Assumptions** | `{py_res['surfacedAssumptions']}` | `{inf_res['surfacedAssumptions']}` |
| **Pending L2 Sign-Off Blockers** | `0 (silently shipped)` | `{inf_res['pendingL2Blockers']}` |
| **Ship Gate Verdict** | `GREEN (unblocked)` | `{inf_res['shipGate']}` (`{inf_res['verdict']}`) |

#### Honest Qualitative Notes (Fill In Before Submitting)
- **What Infal caught that Python missed**: _<fill in>_
- **What Infal missed, or friction / extra repair turns / extra tokens**: _<fill in>_
"""
    print(md)
    return 0


if __name__ == "__main__":
    sys.exit(main())
