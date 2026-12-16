"""Target 7: TypeScript (Node 24 native TS execution + strict annotation & unit test gate)."""

from __future__ import annotations

import json
import re
import shutil
import statistics
import subprocess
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


def run_node_cmd(args: List[str], cwd: Path, timeout_sec: float = 20.0) -> Tuple[int, str, str, float, bool]:
    node_bin = shutil.which("node") or "node"
    t0 = time.perf_counter()
    try:
        p = subprocess.run(
            [node_bin] + args,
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


_FN_DECL_RE = re.compile(
    r"^\s*(?:export\s+)?(?:async\s+)?function\s+([A-Za-z_$][A-Za-z0-9_$]*)\s*(?:<[^>]+>)?\s*\(([^)]*)\)\s*(?::\s*([^{\n]+?))?\s*\{",
    re.MULTILINE,
)


def _split_top_level_params(param_str: str) -> List[str]:
    parts: List[str] = []
    cur: List[str] = []
    depth = 0
    for ch in param_str:
        if ch in "([{<":
            depth += 1
        elif ch in ")]}>":
            depth = max(0, depth - 1)
        if ch == "," and depth == 0:
            item = "".join(cur).strip()
            if item:
                parts.append(item)
            cur = []
        else:
            cur.append(ch)
    tail = "".join(cur).strip()
    if tail:
        parts.append(tail)
    return parts


def _strict_ts_signature_check(code: str) -> List[str]:
    """Fallback strict TypeScript function signature annotation validator when `tsc` is not installed."""
    errs: List[str] = []
    for m in _FN_DECL_RE.finditer(code):
        fname = m.group(1)
        params_raw = (m.group(2) or "").strip()
        ret_raw = (m.group(3) or "").strip()
        line_no = code[: m.start()].count("\n") + 1
        if fname.startswith("test_"):
            continue
        if params_raw:
            for p in _split_top_level_params(params_raw):
                # Strip default initializer (`= ...`) before checking type annotation
                lhs = p.split("=", 1)[0].strip()
                if ":" not in lhs:
                    errs.append(f"Line {line_no}: function '{fname}' parameter '{lhs}' missing TypeScript type annotation")
        if not ret_raw:
            errs.append(f"Line {line_no}: function '{fname}' missing explicit return type annotation")
    return errs


class TypeScriptNodeAdapter(LanguageAdapter):
    target_id = "typescript"
    display_name = "TypeScript (Node 24 严格)"
    file_ext = ".ts"

    def doctor(self) -> Dict[str, Any]:
        node_bin = shutil.which("node")
        if not node_bin:
            return {
                "target": self.target_id,
                "available": False,
                "note": "node runtime not found on PATH",
            }
        rc, out, err, _, _ = run_node_cmd(["--version"], Path("."), timeout_sec=10.0)
        tsc_bin = shutil.which("tsc")
        degraded = tsc_bin is None
        return {
            "target": self.target_id,
            "available": rc == 0,
            "binary": node_bin,
            "version": f"Node {out.strip() or err.strip()}",
            "tsc": tsc_bin is not None,
            "degraded": degraded,
            "missingTools": ["tsc"] if degraded else [],
            "note": (
                "Node native TypeScript execution active; tsc absent — using strict signature annotation check + Node test_* runner."
                if degraded
                else "Full tsc --strict + Node TypeScript toolchain active."
            ),
        }

    def context_pack(self, task: TaskSpec) -> str:
        return (
            "Engineering constraints (TypeScript / Node 24 native ESM):\n"
            "- Export the entry function with `export function ...` and explicit parameter & return type annotations on EVERY business function.\n"
            "- Use `.ts` extensions in relative ESM imports when splitting into multiple files (e.g. `import { fn } from \"./types_rules.ts\";`).\n"
            "- Include at least 2 exported unit test functions (`export function test_...(): void { ... }`) in the entry file throwing an `Error` on assertion failure.\n"
            "- Use only Node built-in modules / standard TypeScript (zero npm dependencies); return pure JSON-serializable values."
        )

    def _prepare_dir(self, code: str, task: TaskSpec, target_dir: Path) -> Tuple[Optional[Dict[str, str]], List[str]]:
        files_map, missing = parse_project_files(code, task.module_files, self.file_ext)
        if missing:
            return None, missing
        (target_dir / "package.json").write_text('{"type": "module"}\n', encoding="utf-8")
        for fname, content in files_map.items():
            (target_dir / fname).write_text(content, encoding="utf-8")
        return files_map, []

    def self_verify(self, code: str, task: TaskSpec, workdir: Path) -> CheckResult:
        t0 = time.perf_counter()
        doc = self.doctor()
        files_map, missing = self._prepare_dir(code, task, workdir)
        if missing or files_map is None:
            return CheckResult(
                ok=False,
                stage="compile",
                diagnostics=(
                    f"MISSING_MODULE_FILES: expected multi-file bundle with `=== FILE: <name>.ts ===` "
                    f"markers; missing: {', '.join(missing)}"
                ),
                elapsed_ms=(time.perf_counter() - t0) * 1000.0,
                toolchain_info=doc,
            )

        entry_stem = task.entry_file or (task.module_files[-1] if task.module_files else "candidate")
        entry_name = f"{entry_stem}.ts"
        ts_files = (
            [f"{stem}.ts" for stem in task.module_files]
            if task.module_files
            else ["candidate.ts"]
        )

        # 1. Strict typecheck (`tsc` if installed, else strict signature validator)
        if doc.get("tsc"):
            tsc_bin = shutil.which("tsc") or "tsc"
            try:
                p = subprocess.run(
                    [tsc_bin, "--noEmit", "--strict", "--target", "ES2022", "--module", "NodeNext",
                     "--moduleResolution", "NodeNext", "--allowImportingTsExtensions", *ts_files],
                    cwd=str(workdir),
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    timeout=30.0,
                )
                if p.returncode != 0:
                    return CheckResult(
                        ok=False,
                        stage="typecheck",
                        diagnostics=(p.stdout.strip() or p.stderr.strip()),
                        elapsed_ms=(time.perf_counter() - t0) * 1000.0,
                        toolchain_info=doc,
                    )
            except subprocess.TimeoutExpired:
                return CheckResult(
                    ok=False,
                    stage="typecheck",
                    diagnostics="[TIMEOUT] tsc --noEmit timed out",
                    elapsed_ms=(time.perf_counter() - t0) * 1000.0,
                    toolchain_info=doc,
                )
        else:
            ann_errs: List[str] = []
            for fname in ts_files:
                per = _strict_ts_signature_check(files_map[fname])
                ann_errs.extend(f"{fname}: {e}" for e in per)
            if ann_errs:
                return CheckResult(
                    ok=False,
                    stage="typecheck",
                    diagnostics="\n".join(ann_errs),
                    elapsed_ms=(time.perf_counter() - t0) * 1000.0,
                    toolchain_info=doc,
                )

        # 2. Import entry module in Node 24 & execute all exported test_*() functions
        test_harness = (
            f'import * as mod from "./{entry_name}";\n'
            f'if (typeof (mod as any)[{json.dumps(task.entry_fn_en)}] !== "function") {{\n'
            f'  console.error("MISSING_EXPORT: entry function {task.entry_fn_en} is not exported");\n'
            f'  process.exit(1);\n'
            f'}}\n'
            'const tests = Object.entries(mod)\n'
            '  .filter(([k, v]) => k.startsWith("test_") && typeof v === "function")\n'
            '  .sort(([a], [b]) => a.localeCompare(b));\n'
            'if (tests.length === 0) {\n'
            '  console.error("NO_TESTS_FOUND: typescript target requires at least 1 exported test_* function");\n'
            '  process.exit(1);\n'
            '}\n'
            'for (const [name, fn] of tests) {\n'
            '  try {\n'
            '    (fn as any)();\n'
            '  } catch (err) {\n'
            '    console.error(`TEST_FAILED ${name}:`, err);\n'
            '    process.exit(1);\n'
            '  }\n'
            '}\n'
            'console.log(`PASSED ${tests.length} tests`);\n'
        )
        (workdir / "_run_tests.ts").write_text(test_harness, encoding="utf-8")
        rc, out, err, _, timed_out = run_node_cmd(["_run_tests.ts"], workdir, timeout_sec=30.0)
        if timed_out or rc != 0:
            stage = "compile" if ("SyntaxError" in err or "ERR_MODULE_NOT_FOUND" in err) else "unit_test"
            return CheckResult(
                ok=False,
                stage=stage,
                diagnostics=(err.strip() or out.strip()),
                elapsed_ms=(time.perf_counter() - t0) * 1000.0,
                toolchain_info=doc,
            )

        return CheckResult(
            ok=True,
            stage="unit_test",
            elapsed_ms=(time.perf_counter() - t0) * 1000.0,
            toolchain_info=doc,
        )

    def run_acceptance(
        self,
        code: str,
        task: TaskSpec,
        cases: List[TestCaseSpec],
        workdir: Path,
    ) -> AcceptanceResult:
        if not cases:
            return AcceptanceResult(passed=True, total=0, passed_count=0)

        run_dir = workdir / f"acc_{time.perf_counter_ns()}"
        run_dir.mkdir(parents=True, exist_ok=True)
        files_map, missing = self._prepare_dir(code, task, run_dir)
        if missing or files_map is None:
            return AcceptanceResult(
                passed=False,
                total=len(cases),
                passed_count=0,
                failed_cases=[{"id": c.id, "error": f"missing_module_files:{','.join(missing)}"} for c in cases],
                error=f"Missing required module files: {', '.join(missing)}",
            )

        entry_stem = task.entry_file or (task.module_files[-1] if task.module_files else "candidate")
        entry_name = f"{entry_stem}.ts"
        cases_payload = [{"id": c.id, "args": c.args} for c in cases]
        (run_dir / "cases.json").write_text(json.dumps(cases_payload, ensure_ascii=False), encoding="utf-8")

        runner_ts = (
            'import fs from "node:fs";\n'
            f'import * as mod from "./{entry_name}";\n'
            f'const fn = (mod as any)[{json.dumps(task.entry_fn_en)}];\n'
            'if (typeof fn !== "function") {\n'
            f'  console.error("Entry function {task.entry_fn_en} not exported");\n'
            '  process.exit(1);\n'
            '}\n'
            'const cases = JSON.parse(fs.readFileSync("cases.json", "utf8"));\n'
            'const out: Record<string, any> = {};\n'
            'for (const c of cases) {\n'
            '  try {\n'
            '    const val = fn(...c.args);\n'
            '    out[c.id] = { ok: true, value: val };\n'
            '  } catch (e: any) {\n'
            '    out[c.id] = { ok: false, error: `${e?.name || "Error"}: ${e?.message || String(e)}` };\n'
            '  }\n'
            '}\n'
            'console.log("__IB_TS_OUT__=" + JSON.stringify(out, (_k, v) => (typeof v === "bigint" ? Number(v) : v)));\n'
        )
        (run_dir / "run_cases.ts").write_text(runner_ts, encoding="utf-8")
        rc, out, err, _, timed_out = run_node_cmd(["run_cases.ts"], run_dir, timeout_sec=30.0)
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
            if ln.startswith("__IB_TS_OUT__="):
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
            prep = (
                "const samples: number[] = new Array(200000);\n"
                "for (let i = 0; i < 200000; i++) samples[i] = ((i * 73 + 19) % 401) - 100;\n"
            )
            call = f"const res = (mod as any)[{json.dumps(fn)}](samples, 220, -40, 0);\n"
        elif gen == "orders_8k":
            prep = (
                "const rows: Record<string, any>[] = [];\n"
                "for (let i = 0; i < 8000; i++) {\n"
                "  const exp = 1000 + (i % 50) * 100;\n"
                "  const rem = i % 10;\n"
                "  const paid = rem === 0 ? exp - 150 : (rem === 1 ? exp + 80 : exp);\n"
                "  const st = rem === 2 ? 'void' : 'paid';\n"
                "  rows.push({ id: `ORD-${i}`, expected_cents: exp, paid_cents: paid, fee_cents: 25, status: st });\n"
                "}\n"
            )
            call = f"const res = (mod as any)[{json.dumps(fn)}](rows, 0);\n"
        elif gen == "jobs_32k":
            prep = (
                "const pri: number[] = new Array(32768);\n"
                "const lat: number[] = new Array(32768);\n"
                "const ret: number[] = new Array(32768);\n"
                "for (let i = 0; i < 32768; i++) {\n"
                "  pri[i] = (i % 3) + 1;\n"
                "  lat[i] = (i * 37 + 11) % 600;\n"
                "  ret[i] = i % 4;\n"
                "}\n"
            )
            call = f"const res = (mod as any)[{json.dumps(fn)}](pri, lat, ret, 0);\n"
        else:
            raise ValueError(f"Unknown perf generator: {gen}")

        return (
            'import * as mod from "./candidate.ts";\n'
            + prep
            + "const t0 = process.hrtime.bigint();\n"
            + call
            + "const t1 = process.hrtime.bigint();\n"
            + 'console.log("__IB_PERF_US__=" + (Number(t1 - t0) / 1000.0).toFixed(3));\n'
            + 'console.log("__IB_PERF_OUT__=" + JSON.stringify(res));\n'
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
        (pdir / "package.json").write_text('{"type": "module"}\n', encoding="utf-8")
        (pdir / "candidate.ts").write_text(code, encoding="utf-8")
        (pdir / "perf_run.ts").write_text(self._perf_script(task, workload), encoding="utf-8")

        total_runs = workload.warmup_iters + max(1, timed_iters)
        internals: List[float] = []
        walls: List[float] = []
        for idx in range(total_runs):
            rc, out, err, wall_ms, timed_out = run_node_cmd(["perf_run.ts"], pdir, timeout_sec=60.0)
            if timed_out or rc != 0:
                return PerfRecord(workload_name=workload.name, ok=False, error=f"run {idx} failed: {(out + err)[:300]}")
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
        snippet = probe.snippets.get(self.target_id)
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
            (probe_dir / "package.json").write_text('{"type": "module"}\n', encoding="utf-8")
            src = probe_dir / f"probe_{probe.id}.ts"
            src.write_text(code_text, encoding="utf-8")
            rc, out, err, _, timed_out = run_node_cmd([src.name], probe_dir, timeout_sec=3.0)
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
