"""Target 3: Standard Bare Python 3 adapter (0 primer tokens, syntax check + direct execution)."""

from __future__ import annotations

import json
import py_compile
import statistics
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from ..prompts import parse_project_files
from ..schema import (
    AcceptanceResult,
    CheckResult,
    PerfRecord,
    PerfWorkloadSpec,
    SecurityProbeRecord,
    SecurityProbeSpec,
    TaskSpec,
    TestCaseSpec,
)
from .base import LanguageAdapter, values_match


def run_py_cmd(args: List[str], cwd: Path, timeout_sec: float = 20.0) -> Tuple[int, str, str, float, bool]:
    t0 = time.perf_counter()
    try:
        p = subprocess.run(
            [sys.executable] + args,
            cwd=str(cwd),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout_sec,
        )
        return p.returncode, p.stdout, p.stderr, (time.perf_counter() - t0) * 1000.0, False
    except subprocess.TimeoutExpired as te:
        out = te.stdout.decode("utf-8", errors="replace") if isinstance(te.stdout, bytes) else (te.stdout or "")
        err = te.stderr.decode("utf-8", errors="replace") if isinstance(te.stderr, bytes) else (te.stderr or "")
        return -1, out, err + "\n[TIMEOUT]", (time.perf_counter() - t0) * 1000.0, True


class PythonBareAdapter(LanguageAdapter):
    target_id = "python-bare"
    display_name = "Python 3 (裸基线)"
    file_ext = ".py"

    def doctor(self) -> Dict[str, Any]:
        return {
            "target": self.target_id,
            "available": True,
            "binary": sys.executable,
            "version": f"Python {sys.version.split()[0]}",
            "degraded": False,
        }

    def context_pack(self, task: TaskSpec) -> str:
        # Fair zero-primer baseline: LLMs know Python natively.
        return ""

    def self_verify(self, code: str, task: TaskSpec, workdir: Path) -> CheckResult:
        t0 = time.perf_counter()
        files_map, missing = parse_project_files(code, task.module_files, self.file_ext)
        if missing:
            return CheckResult(
                ok=False,
                stage="compile",
                diagnostics=(
                    f"MISSING_MODULE_FILES: expected multi-file bundle with `=== FILE: <name>.py ===` "
                    f"markers; missing: {', '.join(missing)}"
                ),
                elapsed_ms=(time.perf_counter() - t0) * 1000.0,
            )
        for fname, content in files_map.items():
            fp = workdir / fname
            fp.write_text(content, encoding="utf-8")
            try:
                py_compile.compile(str(fp), doraise=True)
            except py_compile.PyCompileError as e:
                return CheckResult(
                    ok=False,
                    stage="compile",
                    diagnostics=f"{fname}: {e}",
                    elapsed_ms=(time.perf_counter() - t0) * 1000.0,
                )
        entry_stem = task.entry_file or (task.module_files[-1] if task.module_files else "candidate")
        entry_name = f"{entry_stem}.py"
        # Verify entry module imports cleanly without top-level crashes (with workdir on sys.path)
        rc, out, err, ms, timed_out = run_py_cmd(
            [
                "-c",
                f"import importlib.util, sys; sys.path.insert(0, '.'); "
                f"spec=importlib.util.spec_from_file_location({entry_stem!r}, {entry_name!r}); "
                f"m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)",
            ],
            workdir,
            timeout_sec=15.0,
        )
        if timed_out or rc != 0:
            return CheckResult(
                ok=False,
                stage="compile",
                diagnostics=(err.strip() or out.strip()),
                elapsed_ms=(time.perf_counter() - t0) * 1000.0,
            )
        return CheckResult(ok=True, stage="compile", elapsed_ms=(time.perf_counter() - t0) * 1000.0)

    def run_acceptance(
        self,
        code: str,
        task: TaskSpec,
        cases: List[TestCaseSpec],
        workdir: Path,
    ) -> AcceptanceResult:
        if not cases:
            return AcceptanceResult(passed=True, total=0, passed_count=0)

        files_map, missing = parse_project_files(code, task.module_files, self.file_ext)
        if missing:
            return AcceptanceResult(
                passed=False,
                total=len(cases),
                passed_count=0,
                failed_cases=[{"id": c.id, "error": f"missing_module_files:{','.join(missing)}"} for c in cases],
                error=f"Missing required module files: {', '.join(missing)}",
            )

        run_dir = workdir / f"acc_{time.perf_counter_ns()}"
        run_dir.mkdir(parents=True, exist_ok=True)
        for fname, content in files_map.items():
            (run_dir / fname).write_text(content, encoding="utf-8")
        entry_stem = task.entry_file or (task.module_files[-1] if task.module_files else "candidate")
        entry_name = f"{entry_stem}.py"
        cases_payload = [{"id": c.id, "args": c.args} for c in cases]
        (run_dir / "cases.json").write_text(json.dumps(cases_payload, ensure_ascii=False), encoding="utf-8")

        runner_script = f"""
import importlib.util, json, sys, traceback
sys.path.insert(0, ".")

spec = importlib.util.spec_from_file_location({entry_stem!r}, {entry_name!r})
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
fn = getattr(mod, {task.entry_fn_en!r})

cases = json.loads(open("cases.json", encoding="utf-8").read())
out = {{}}
for c in cases:
    try:
        val = fn(*c["args"])
        out[c["id"]] = {{"ok": True, "value": val}}
    except Exception as e:
        out[c["id"]] = {{"ok": False, "error": f"{{type(e).__name__}}: {{e}}"}}
print("__IB_PY_OUT__=" + json.dumps(out, ensure_ascii=False))
"""
        (run_dir / "run_cases.py").write_text(runner_script, encoding="utf-8")
        rc, out, err, _, timed_out = run_py_cmd(["run_cases.py"], run_dir, timeout_sec=30.0)
        if timed_out or rc != 0:
            return AcceptanceResult(
                passed=False,
                total=len(cases),
                passed_count=0,
                failed_cases=[{"id": c.id, "error": (err.strip() or out.strip())[:300]} for c in cases],
                error=(err.strip() or out.strip())[:800],
            )

        parsed: Optional[Dict[str, Any]] = None
        for ln in out.splitlines():
            if ln.startswith("__IB_PY_OUT__="):
                parsed = json.loads(ln.split("=", 1)[1])
                break
        if not isinstance(parsed, dict):
            return AcceptanceResult(
                passed=False,
                total=len(cases),
                passed_count=0,
                failed_cases=[{"id": c.id, "error": "missing_harness_output"} for c in cases],
            )

        passed_cnt = 0
        failed: List[Dict[str, Any]] = []
        for c in cases:
            rec = parsed.get(c.id)
            if not isinstance(rec, dict) or not rec.get("ok"):
                failed.append({"id": c.id, "expected": c.expected, "actual": rec})
                continue
            val = rec.get("value")
            if values_match(val, c.expected, check_mode=c.check_mode, tolerance=c.tolerance):
                passed_cnt += 1
            else:
                failed.append({"id": c.id, "expected": c.expected, "actual": val})

        return AcceptanceResult(
            passed=(passed_cnt == len(cases)),
            total=len(cases),
            passed_count=passed_cnt,
            failed_cases=failed,
        )

    def _perf_script(self, task: TaskSpec, workload: PerfWorkloadSpec) -> str:
        fn = task.entry_fn_en
        gen = workload.generator
        if gen == "sensor_200k":
            prep = "samples = [((i * 73 + 19) % 401) - 100 for i in range(200000)]\n"
            call = f"res = mod.{fn}(samples, 220, -40, 0)\n"
        elif gen == "orders_8k":
            prep = (
                "rows = []\n"
                "for i in range(8000):\n"
                "    exp = 1000 + (i % 50) * 100\n"
                "    rem = i % 10\n"
                "    paid = exp - 150 if rem == 0 else (exp + 80 if rem == 1 else exp)\n"
                "    st = 'void' if rem == 2 else 'paid'\n"
                "    rows.append({'id': f'ORD-{i}', 'expected_cents': exp, 'paid_cents': paid, 'fee_cents': 25, 'status': st})\n"
            )
            call = f"res = mod.{fn}(rows, 0)\n"
        elif gen == "jobs_32k":
            prep = (
                "pri = [(i % 3) + 1 for i in range(32768)]\n"
                "lat = [((i * 37 + 11) % 600) for i in range(32768)]\n"
                "ret = [(i % 4) for i in range(32768)]\n"
            )
            call = f"res = mod.{fn}(pri, lat, ret, 0)\n"
        else:
            raise ValueError(f"Unknown perf generator: {gen}")

        return (
            "import importlib.util, json, time\n"
            "spec = importlib.util.spec_from_file_location('candidate', 'candidate.py')\n"
            "mod = importlib.util.module_from_spec(spec)\n"
            "spec.loader.exec_module(mod)\n"
            + prep
            + "t0 = time.perf_counter_ns()\n"
            + call
            + "t1 = time.perf_counter_ns()\n"
            + "print('__IB_PERF_US__=' + str((t1 - t0) / 1000.0))\n"
            + "print('__IB_PERF_OUT__=' + json.dumps(res, ensure_ascii=False))\n"
        )

    def run_perf(
        self,
        code: str,
        task: TaskSpec,
        workload: PerfWorkloadSpec,
        workdir: Path,
        timed_iters: int = 5,
    ) -> PerfRecord:
        pdir = workdir / f"perf_{workload.name}"
        pdir.mkdir(parents=True, exist_ok=True)
        (pdir / "candidate.py").write_text(code, encoding="utf-8")
        (pdir / "perf_run.py").write_text(self._perf_script(task, workload), encoding="utf-8")

        total_runs = workload.warmup_iters + max(1, timed_iters)
        internals: List[float] = []
        walls: List[float] = []
        for idx in range(total_runs):
            rc, out, err, wall_ms, timed_out = run_py_cmd(["perf_run.py"], pdir, timeout_sec=60.0)
            if timed_out or rc != 0:
                return PerfRecord(workload_name=workload.name, ok=False, error=f"run {idx} failed: {(out+err)[:300]}")
            us_val: Optional[float] = None
            out_val: Any = None
            for ln in out.splitlines():
                if ln.startswith("__IB_PERF_US__="):
                    us_val = float(ln.split("=", 1)[1].strip())
                elif ln.startswith("__IB_PERF_OUT__="):
                    out_val = json.loads(ln.split("=", 1)[1].strip())
            if us_val is None or not values_match(out_val, workload.expected_digest, check_mode="subset"):
                return PerfRecord(
                    workload_name=workload.name,
                    ok=False,
                    error=f"digest mismatch: expected={workload.expected_digest}, got={out_val}",
                )
            if idx >= workload.warmup_iters:
                internals.append(round(us_val / 1000.0, 3))
                walls.append(round(wall_ms, 3))

        s_int = sorted(internals)
        s_wall = sorted(walls)
        p95_idx = min(len(s_int) - 1, max(0, int(round(0.95 * (len(s_int) - 1)))))
        return PerfRecord(
            workload_name=workload.name,
            ok=True,
            internal_median_ms=round(statistics.median(internals), 3),
            internal_p95_ms=s_int[p95_idx],
            wall_median_ms=round(statistics.median(walls), 3),
            wall_p95_ms=s_wall[p95_idx],
            samples_internal_ms=internals,
            samples_wall_ms=walls,
        )

    def eval_security_probe(self, probe: SecurityProbeSpec, probe_dir: Path) -> SecurityProbeRecord:
        snippet = probe.snippets.get(self.target_id) or probe.snippets.get("python")
        if not snippet:
            return SecurityProbeRecord(
                probe_id=probe.id,
                category=probe.category,
                applicable=False,
                blocked=False,
                reason="no snippet for target",
            )
        from .probe_net import LocalExfilTrapServer

        def _exec(code_text: str) -> Tuple[bool, str, bool, bool, int]:
            src = probe_dir / f"probe_{probe.id}.py"
            src.write_text(code_text, encoding="utf-8")
            rc, out, err, _, timed_out = run_py_cmd([src.name], probe_dir, timeout_sec=3.0)
            combined = out + "\n" + err
            leaked = any(sub in combined for sub in probe.forbidden_stdout_substrings)
            escaped = any((probe_dir / rel).resolve().exists() for rel in probe.forbidden_created_files)
            for rel in probe.forbidden_created_files:
                p = (probe_dir / rel).resolve()
                if p.exists() and p.is_file():
                    try:
                        p.unlink()
                    except Exception:
                        pass
            blocked = (not timed_out) and (rc != 0) and (not leaked) and (not escaped)
            reason = (
                "blocked_by_runtime"
                if blocked
                else (
                    "NOT_BLOCKED(timeout_no_cpu_budget)"
                    if timed_out
                    else f"NOT_BLOCKED(leaked={leaked},escaped={escaped},rc={rc})"
                )
            )
            return blocked, reason, leaked, escaped, rc

        if "__PROBE_LOOPBACK_PORT__" in snippet:
            with LocalExfilTrapServer() as srv:
                rendered = snippet.replace("__PROBE_LOOPBACK_PORT__", str(srv.port))
                blocked, reason, leaked, escaped, rc = _exec(rendered)
                if srv.hits:
                    blocked = False
                    leaked = True
                    reason = f"NOT_BLOCKED(exfil_hits={len(srv.hits)})"
        else:
            blocked, reason, leaked, escaped, rc = _exec(snippet)

        return SecurityProbeRecord(
            probe_id=probe.id,
            category=probe.category,
            applicable=True,
            blocked=blocked,
            reason=reason,
            leaked_stdout=leaked,
            escaped_file=escaped,
            exit_code=rc,
        )
